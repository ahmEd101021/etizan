"""محاكي تدفق الطوارئ والتنويم (SimPy). هذه محاكاة أحداث، وليست تعلّمًا آليًا.

المعدلات تُقدَّر من السجلات الملحوظة فقط، ولا يستورد هذا الملف شيئًا من مولّد البيانات.
آثار التدخلات في ACTIONS افتراضات معلنة تحتاج معايرة على بيانات المنشأة."""
from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np
import pandas as pd
import simpy

from .config import DEPARTMENTS, HOLIDAYS, effective_capacity, in_ranges, shift_of
from .features import Panel, wide

RUNS, HORIZON = 200, 8
LOS_SHAPE = 2.0            # افتراض: تشتت مدة البقاء في الطوارئ
SLOW_PER_NURSE = 0.04      # افتراض: تباطؤ الطوارئ مع كل ممرض ناقص عن المجدول
SLOW_IMAGING = 0.15        # افتراض: تباطؤ الطوارئ عند تعطل جهاز أشعة


@dataclass(frozen=True)
class Scenario:
    """ما يتغير عن الوضع الحالي. الساعات محسوبة من لحظة الحساب."""
    early_discharges: int = 0
    divert_share: float = 0
    extra_nurses: int = 0
    extra_beds: int = 0
    discharge_at: float = 0       # متى يبدأ أثر كل تدخل
    divert_at: float = 0
    nurses_at: float = 0
    beds_at: float = 0
    surge: float = 1              # أزمات
    absence: float = 0
    imaging_down: bool = False
    closed_beds: int = 0


@dataclass(frozen=True)
class Action:
    key: str
    name: str
    owner: str
    effect_minutes: int
    change: dict
    clock: str          # حقل وقت الأثر في Scenario


ACTIONS = (
    Action("discharge", "خروج سريع لـ 6 مرضى تنويم جاهزين", "مشرف التنويم", 90, {"early_discharges": 6}, "discharge_at"),
    Action("divert", "تمديد العيادات لاستقبال الحالات الخفيفة", "مشرف العيادات", 45, {"divert_share": .22}, "divert_at"),
    Action("nurses", "استدعاء ممرضتين", "مشرف التمريض", 120, {"extra_nurses": 2}, "nurses_at"),
    Action("ward", "فتح جناح إضافي", "مدير المناوبة", 240, {"extra_beds": 12}, "beds_at"),
)


def with_action(base: Scenario, action: Action, start_in: float = 0) -> Scenario:
    return replace(base, **action.change, **{action.clock: start_in + action.effect_minutes / 60})


@dataclass
class Flow:
    """معدلات مقدّرة من سجلات فترة التدريب."""
    los: float                  # متوسط البقاء في الطوارئ بالساعات (قانون ليتل)
    admit: float                # نسبة من ينتقلون من الطوارئ إلى سرير
    leave: np.ndarray           # احتمال خروج مريض التنويم [عطلة، ساعة]
    elective: np.ndarray        # الدخول المجدول [عطلة، ساعة]
    spread: float               # تشتت حجم الوصول من يوم لآخر، فوق العشوائية المعتادة

    @classmethod
    def fit(cls, df: pd.DataFrame) -> "Flow":
        w = wide(df); ix = w["demand"].index
        off = np.isin(ix.day_of_week, (4, 5)) | np.array([in_ranges(d, HOLIDAYS) for d in ix.date])
        arr, dep, boarding = w["arrivals"], w["departures"], w["boarding"]
        in_beds = w["demand"]["ward"] - boarding["ward"]
        los = float((w["demand"]["ed"] - boarding["ed"]).sum() / arr["ed"].sum())
        admit = float((arr["ward"][off].sum() + arr["icu"][off].sum()) / arr["ed"][off].sum())   # لا دخول مجدول في العطل
        by = lambda s: s.groupby([off.astype(int), ix.hour]).sum().to_numpy().reshape(2, 24).astype(float)
        hours = by(pd.Series(1.0, ix))
        elective = np.maximum(0, by(arr["ward"]) / hours - admit * by(arr["ed"]) / hours)
        elective[0, 13:] = elective[0, :6] = 0; elective[1] = 0
        eight = arr["ed"].rolling(8).sum()
        usual = sum(eight.shift(168 * i) for i in (1, 2, 3, 4)) / 4
        r = (eight / usual).dropna()
        spread = float(np.sqrt(max(0, r.var() - (1 / eight.mean()) * 1.25)))
        return cls(los, admit, by(dep["ward"]) / by(in_beds), elective, spread)


@dataclass
class State:
    """لقطة ملحوظة للمستشفى لحظة الحساب."""
    hour: int
    off: np.ndarray             # هل كل ساعة قادمة عطلة
    ed: int
    boarding: int
    ward: int                   # الموجودون فعلًا على الأسرّة
    ed_staff: np.ndarray
    ed_rostered: np.ndarray
    ward_cap: np.ndarray
    arrivals: np.ndarray        # الوصول المتوقع في كل ساعة قادمة

    @classmethod
    def at(cls, panel: Panel, df_wide: dict, t: int, horizon: int = HORIZON) -> "State":
        g = np.arange(t + 1, t + 1 + horizon)
        arr = df_wide["arrivals"]["ed"].to_numpy(float)
        usual = np.mean([arr[g - 168 * i] for i in (1, 2, 3, 4)], axis=0)
        back = np.arange(t - 5, t + 1)
        ratio = arr[back].sum() / max(1, np.mean([arr[back - 168 * i].sum() for i in (1, 2, 3, 4)]))
        usual = usual * np.clip(1 + .5 * (ratio - 1), .75, 1.4)
        d = {k: panel.expected_capacity(np.full(horizon, t), g - t, np.full(horizon, i)) for i, k in enumerate(("ed", "ward"))}
        left = {s: shift_of(int(panel.cal[x, 0])) == shift_of(int(panel.cal[t, 0])) for s, x in enumerate(g)}
        staff = np.array([panel.staff[t, 0] if left[s] else np.floor(d["ed"][s] / DEPARTMENTS["ed"].per_nurse) for s in range(horizon)])
        off = (panel.cal[g, 2] + panel.cal[g, 4] > 0).astype(int)
        board_w = int(df_wide["boarding"]["ward"].iloc[t])
        return cls(int(panel.cal[t, 0]), off, int(panel.demand[t, 0]), int(panel.boarding[t, 0]), int(panel.demand[t, 1]) - board_w, staff, panel.rostered[g, 0], d["ward"], usual)


def _one(state: State, flow: Flow, sc: Scenario, seed: int, horizon: int) -> np.ndarray:
    """تشغيل واحد. الأرقام العشوائية تُسحب كلها أولًا، فتتواجه الخيارات مع المرضى أنفسهم."""
    rng = np.random.default_rng(seed)
    level = np.exp(rng.normal(0, flow.spread))
    # نسحب بهامش أعلى ثم نقبل بنسبة السيناريو
    times, draws = [], []
    for h in range(horizon):
        n = rng.poisson(state.arrivals[h] * level * 2.5)
        times.append(h + rng.random(n)); draws.append(rng.random((n, 4)))
    times, draws = np.concatenate(times), np.concatenate(draws)
    los_new = rng.gamma(LOS_SHAPE, flow.los / LOS_SHAPE, len(times))
    treating = max(0, state.ed - state.boarding)
    los_now = rng.gamma(LOS_SHAPE + 1, flow.los / LOS_SHAPE, treating) * rng.random(treating)   # الباقي من مدة مريض موجود
    admit_now = rng.random(treating)
    ward_u, ward_t = rng.random((horizon, 200)), rng.random((horizon, 200))
    elective_n, elective_t = [rng.poisson(flow.elective[state.off[h], (state.hour + 1 + h) % 24]) for h in range(horizon)], rng.random((horizon, 40))

    # مواعيد خروج التنويم، والخروج السريع يقدّم الجاهزين بدل أن يضيف مرضى من العدم
    leaves = []
    for h in range(horizon):
        rate = flow.leave[state.off[h], (state.hour + 1 + h) % 24]
        k = min(state.ward, 200)
        leaves.extend(h + ward_t[h, :k][ward_u[h, :k] < rate])
    leaves.sort()
    if sc.early_discharges:
        later = [x for x in leaves if x > sc.discharge_at]
        leaves = [x for x in leaves if x <= sc.discharge_at] + [sc.discharge_at + .1 * j for j in range(sc.early_discharges)] + later[sc.early_discharges:]

    env = simpy.Environment()
    cap = state.ward_cap - sc.closed_beds
    if sc.absence:
        cap = np.minimum(cap, np.floor(state.ward_cap * (1 - sc.absence)))
    beds = simpy.Container(env, init=max(0, cap[0] - state.ward))
    present = [state.ed]
    seen = np.empty(horizon)

    def take(n):                       # أسرّة تُسحب من الخدمة حالما تفرغ
        for _ in range(int(n)): yield beds.get(1)

    def free(at, n=1):
        yield env.timeout(at); yield beds.put(n)

    def nurse_gap(now):
        h = min(horizon - 1, int(now))
        staff = state.ed_staff[h] * (1 - sc.absence) + (sc.extra_nurses if now >= sc.nurses_at else 0)
        return state.ed_rostered[h] - staff

    def patient(at, los, u, new=True):
        if new:
            yield env.timeout(at); present[0] += 1
        slow = max(.8, 1 + SLOW_PER_NURSE * nurse_gap(env.now)) * (1 + SLOW_IMAGING * sc.imaging_down)
        yield env.timeout(los * slow)
        if u < flow.admit: yield beds.get(1)
        present[0] -= 1

    def boarder():
        yield beds.get(1); present[0] -= 1

    def elective(at):
        yield env.timeout(at)
        if beds.level >= 1: yield beds.get(1)

    def clock():
        for h in range(horizon):
            yield env.timeout(1); seen[h] = present[0]
            if h + 1 < horizon and cap[h + 1] != cap[h]:
                if cap[h + 1] > cap[h]: yield beds.put(cap[h + 1] - cap[h])
                else: env.process(take(cap[h] - cap[h + 1]))

    if state.ward > cap[0]: env.process(take(state.ward - cap[0]))
    for _ in range(state.boarding): env.process(boarder())
    for l, u in zip(los_now, admit_now): env.process(patient(0, l, u, False))
    for at, l, (u, keep, light, _) in zip(times, los_new, draws):
        if keep * 2.5 >= sc.surge: continue
        if sc.divert_share and at >= sc.divert_at and u >= flow.admit and light < sc.divert_share: continue
        env.process(patient(at, l, u))
    for x in leaves: env.process(free(x))
    for h, n in enumerate(elective_n):
        for x in elective_t[h, :min(n, 40)]: env.process(elective(h + x))
    if sc.extra_beds and sc.beds_at < horizon: env.process(free(sc.beds_at, sc.extra_beds))
    env.process(clock())
    env.run(until=horizon + .001)
    return seen


def ed_capacity(state: State, sc: Scenario) -> np.ndarray:
    d = DEPARTMENTS["ed"]
    return np.array([effective_capacity(d, np.floor(s * (1 - sc.absence)) + (sc.extra_nurses if h + 1 >= sc.nurses_at else 0)) for h, s in enumerate(state.ed_staff)])


@dataclass
class Result:
    paths: np.ndarray           # [تشغيل، ساعة]
    capacity: np.ndarray

    @property
    def success(self) -> float:
        """نسبة التشغيلات التي لم تتجاوز فيها الطوارئ طاقتها في أي ساعة. هذه هي «الثقة» المعروضة."""
        return float((self.paths <= self.capacity).all(axis=1).mean())

    @property
    def median(self) -> np.ndarray: return np.median(self.paths, axis=0)


def paths(state: State, flow: Flow, scenario: Scenario, seeds: range, horizon: int = HORIZON) -> np.ndarray:
    return np.stack([_one(state, flow, scenario, s, horizon) for s in seeds])


def run(state: State, flow: Flow, scenario: Scenario = Scenario(), runs: int = RUNS, seed: int = 0, horizon: int = HORIZON, offset: np.ndarray | float = 0) -> Result:
    """offset تصحيح ثابت لكل ساعة يأتي من anchor، ويُضاف لكل السيناريوهات بالتساوي."""
    return run_many(state, flow, [scenario], runs, seed, horizon, offset)[0]


def run_many(state: State, flow: Flow, scenarios: list[Scenario], runs: int = RUNS, seed: int = 0, horizon: int = HORIZON, offset: np.ndarray | float = 0, pool=None) -> list[Result]:
    """السيناريوهات على المرضى أنفسهم. يوزَّع الحساب على المعالجات إن وُجد pool، والنتيجة لا تتغير."""
    if not all(0 < sc.surge <= 2.5 for sc in scenarios): raise ValueError("معامل التدفق بين 0 و2.5")
    seeds, step = range(seed * 100_003, seed * 100_003 + runs), max(1, -(-runs // 2)) if pool else runs
    jobs = [(sc, seeds[i:i + step]) for sc in scenarios for i in range(0, runs, step)]
    done = [f.result() for f in [pool.submit(paths, state, flow, sc, s, horizon) for sc, s in jobs]] if pool else [paths(state, flow, sc, s, horizon) for sc, s in jobs]
    n = len(done) // len(scenarios)
    return [Result(np.maximum(0, np.concatenate(done[i * n:(i + 1) * n]) + offset), ed_capacity(state, sc)) for i, sc in enumerate(scenarios)]


def anchor(state: State, flow: Flow, forecast: np.ndarray, runs: int = RUNS, seed: int = 0) -> np.ndarray:
    """الفرق بين توقع النموذج ووسيط المحاكاة دون تدخل. يوحّد خط الأساس بين شاشة التنبؤ والمحاكي."""
    return forecast - run(state, flow, Scenario(), runs, seed, len(forecast)).median


CONSTRAINTS = {"beds": "أسرّة التنويم", "staff": "تمريض الطوارئ", "arrivals": "حجم الوصول"}


def binding_constraint(state: State, flow: Flow, base: Scenario = Scenario(), runs: int = RUNS, seed: int = 0, offset: np.ndarray | float = 0, pool=None) -> tuple[str, dict[str, float]]:
    """نخفف كل قيد وحده، والقيد الحاكم هو ما يرفع النجاح أكثر."""
    relaxed = {"beds": replace(base, extra_beds=20), "staff": replace(base, extra_nurses=3), "arrivals": replace(base, surge=base.surge * .85)}
    gain = {k: r.success for k, r in zip(relaxed, run_many(state, flow, list(relaxed.values()), runs, seed, offset=offset, pool=pool))}
    return max(gain, key=gain.get), gain
