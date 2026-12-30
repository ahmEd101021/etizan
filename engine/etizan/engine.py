"""واجهة المحرك: تجمع التنبؤ والقاعدة والمحاكي في لقطة واحدة تستعملها الشاشات والمساعد."""
from __future__ import annotations

import json
from dataclasses import asdict
from multiprocessing import get_context
from concurrent.futures import ProcessPoolExecutor
from threading import Thread
from pathlib import Path

import numpy as np
import pandas as pd

from .config import CALIB_END, DEPARTMENTS, KEYS, TRAIN_END
from .features import FEATURES, NAMES, Panel, wide
from .forecast import CALIB_DAYS, Forecaster, adjustment, apply, cell, exceed_probability
from .generator import generate
from .simulate import ACTIONS, CONSTRAINTS, HORIZON, Flow, Result, Scenario, State, anchor, binding_constraint, run_many, with_action

from .shared import shared

ARTIFACTS = Path(__file__).resolve().parents[1] / "artifacts"


def status(load: float) -> str:
    return "يتجاوز" if load > 1 else "ترقّب" if load > .9 else "متزن" if load >= .8 else "طاقة متاحة"


class Engine:
    def __init__(self, df: pd.DataFrame | None = None, artifacts: Path = ARTIFACTS, workers: int = 0):
        df = generate()[0] if df is None else df
        self.panel, self.wide = Panel(df), wide(df)
        self.model = Forecaster.load(artifacts / "model")
        self.metrics = json.loads((artifacts / "metrics.json").read_text('utf-8'))
        self.flow = Flow.fit(df[df.time < TRAIN_END])
        self.pool = ProcessPoolExecutor(workers, mp_context=get_context("spawn")) if workers > 1 else None

    def warm(self, hours: range) -> None:
        """يحسب الساعات القادمة مسبقًا في الخلفية، فلا ينتظرها المستخدم."""
        if self.pool: Thread(target=lambda: [self.options(t) for t in hours], daemon=True).start()

    def index(self, when: str) -> int:
        """موضع الساعة المطلوبة. لا يقبل فترة التدريب، ولا آخر يوم لأن توقعه لا يكتمل."""
        t = self.panel.index.get_loc(pd.Timestamp(when))
        if not self.panel.index.get_loc(pd.Timestamp(CALIB_END)) <= t < len(self.panel.index) - 24:
            raise ValueError("اختر ساعة من فترة الاختبار")
        return t

    @shared(maxsize=16)
    def _adjustment(self, week: int) -> np.ndarray:
        """ضبط النطاق ثابت طوال الأسبوع، ويُحسب من أخطاء ماضية فقط."""
        x, m = self.panel.build(np.arange(week - CALIB_DAYS * 24, week, 6))
        goal = m["t"] + m["h"]
        y = np.where(goal < week, self.panel.load[np.minimum(goal, week - 1), m["d"]], np.nan)
        return adjustment(self.model.raw(x), y, **m, start=week)

    @shared(maxsize=512)
    def forecast(self, t: int) -> dict:
        p = self.panel
        week = t - (t - p.index.get_loc(pd.Timestamp(CALIB_END))) % 168
        x, m = p.build(np.array([t]))
        q = apply(self.model.raw(x), self._adjustment(week)[cell(m["h"], m["d"])])
        cap = p.expected_capacity(**m)
        shape = lambda v: v.reshape(24, len(KEYS))
        prob = np.where(p.rostered[t + m["h"], m["d"]] > 0, exceed_probability(q, cap / p.beds[m["d"]]), 0)
        return {"q": q.reshape(24, len(KEYS), 3) * p.beds[None, :, None], "cap": shape(cap), "prob": shape(prob), "x": x.reshape(24, len(KEYS), -1)}

    @shared(maxsize=64)
    def _base(self, t: int) -> tuple[State, np.ndarray]:
        s = State.at(self.panel, self.wide, t)
        return s, anchor(s, self.flow, self.forecast(t)["q"][:HORIZON, 0, 1])

    def departments(self, t: int) -> list[dict]:
        f, out = self.forecast(t), []
        for i, k in enumerate(KEYS):
            cap, now = f["cap"][:HORIZON, i], self.panel.demand[t, i]
            cap_now = self.panel.capacity[t, i]
            load = np.divide(f["q"][:HORIZON, i, 1], cap, out=np.zeros(HORIZON), where=cap > 0)
            peak = int(load.argmax())
            out.append({"key": k, "name": DEPARTMENTS[k].name, "open": bool(cap_now > 0), "patients": int(now), "capacity": int(cap_now), "load_pct": round(100 * now / cap_now) if cap_now else 0,
                        "peak_pct": round(100 * load[peak]), "peak_at": f"{self.panel.index[t + 1 + peak]:%H:%M}", "status": status(max(load[peak], now / cap_now if cap_now else 0)),
                        "highest_hourly_risk_pct": round(100 * float(f["prob"][:HORIZON, i].max()))})
        return out

    def reasons(self, t: int, dept: int = 0, hour: int | None = None, top: int = 4) -> list[dict]:
        """أهم ما رفع التوقع أو خفضه، بعدد المرضى."""
        f = self.forecast(t)
        h = int(f["q"][:HORIZON, dept, 1].argmax()) if hour is None else hour - 1
        v = self.model.explain(f["x"][h, dept][None])[0] * self.panel.beds[dept]
        return [{"reason": NAMES[FEATURES[i]], "patients": round(float(v[i]), 1)} for i in np.argsort(-np.abs(v))[:top]]

    def _state(self, t: int, relief: tuple[int, ...]) -> tuple[State, np.ndarray]:
        s, off = self._base(t)
        return s, off - np.resize(relief, HORIZON) if relief else off

    def _try(self, t: int, choices: list[tuple[str, ...]], crisis: Scenario = Scenario(), runs: int = 200, relief: tuple[int, ...] = ()) -> list[Result]:
        """كل اختيار مجموعة إجراءات، والمجموعة الفارغة تعني دون تدخل."""
        def plan(keys):
            sc = crisis
            for a in ACTIONS:
                if a.key in keys: sc = with_action(sc, a)
            return sc
        s, off = self._state(t, relief)
        return run_many(s, self.flow, [plan(k) for k in choices], runs, offset=off, pool=self.pool)

    @shared(256)
    def outlook(self, t: int, relief: tuple[int, ...] = ()) -> dict:
        """المتوقع مع القرار القائم فقط، دون حساب خيارات لا يمكن اعتمادها الآن."""
        return self._summary(self._try(t, [()], relief=relief)[0])

    @staticmethod
    def _summary(r: Result) -> dict:
        return {"success_pct": round(100 * r.success), "peak_patients": int(r.median.max()), "path": [int(x) for x in r.median]}

    @staticmethod
    def _row(key, name, owner, minutes, r, base, breach, ok, why) -> dict:
        return {"key": key, "name": name, "owner": owner, "success_pct": round(100 * r.success), "gain_points": round(100 * (r.success - base.success)), "effect_minutes": minutes,
                "minutes_left_to_start": breach * 60 - minutes if breach and ok else None, "peak_patients": int(r.median.max()), "feasible": ok, "why_not": why, "path": [int(x) for x in r.median]}

    @shared(maxsize=64)
    def relief(self, t: int, keys: tuple[str, ...]) -> tuple[int, ...]:
        """كم مريضًا يخففه القرار في كل ساعة، بمقارنة المرضى الافتراضيين أنفسهم مع القرار ودونه."""
        without, after = self._try(t, [(), keys])
        d = without.paths - after.paths
        return tuple(int(round(x)) for x in np.maximum(0, d.mean(axis=0)))

    @shared(maxsize=256)
    def options(self, t: int, crisis: Scenario = Scenario(), runs: int = 200, relief: tuple[int, ...] = (), taken: tuple[str, ...] = ()) -> dict:
        """relief ما يخففه قرار قائم في الساعات القادمة، وtaken إجراءاته، فلا تُعرض مرة ثانية. يجرّب «دون تدخل» وكل إجراء على المرضى الافتراضيين أنفسهم، ويرتبها بالنجاح."""
        s, off = self._state(t, relief)
        actions = [a for a in ACTIONS if a.key not in taken]
        base, *tries = self._try(t, [(), *((a.key,) for a in actions)], crisis, runs, relief)
        over = np.flatnonzero(base.median > base.capacity)
        breach = int(over[0]) + 1 if len(over) else None
        clinics_open = self.panel.capacity[t, KEYS.index("clinics")] > 0
        rows = []
        for a, r in zip(actions, tries):
            ok, why = True, ""
            if a.key == "divert" and not clinics_open: ok, why = False, "لا يوجد كادر عيادات في هذه المناوبة"
            elif breach and a.effect_minutes > breach * 60: ok, why = False, "أثره يبدأ بعد التجاوز المتوقع"
            rows.append(self._row(a.key, a.name, a.owner, a.effect_minutes, r, base, breach, ok, why))
        useful = sorted((x for x in rows if x["feasible"] and x["gain_points"] > 0), key=lambda x: -x["success_pct"])[:2]
        if len(useful) == 2:
            a, b = useful
            both = self._row(f"{a['key']}+{b['key']}", f"{a['name']}، مع {b['name']}", f"{a['owner']} و{b['owner']}", max(a["effect_minutes"], b["effect_minutes"]), self._try(t, [(a["key"], b["key"])], crisis, runs, relief)[0], base, breach, True, "")
            if both["success_pct"] >= a["success_pct"] + 3: rows.append(both)       # لا نعرض الجمع إلا إذا أضاف شيئًا
        rows.sort(key=lambda r: (not r["feasible"], -r["success_pct"], r["effect_minutes"]))
        key, _ = binding_constraint(s, self.flow, crisis, runs, offset=off, pool=self.pool)
        return {"runs": runs, "horizon_hours": HORIZON, "without_action": self._summary(base),
                "capacity": [int(c) for c in base.capacity], "expected_breach_in_hours": breach, "binding_constraint": CONSTRAINTS[key], "options": rows, "crisis": asdict(crisis)}

    def snapshot(self, t: int) -> dict:
        return {"time": f"{self.panel.index[t]:%Y-%m-%d %H:%M}", "data": "بيانات اصطناعية", "departments": self.departments(t), "ed_waiting_for_bed": int(self.panel.boarding[t, 0]),
                "ed_forecast_reasons": self.reasons(t), "watch_threshold_pct": round(100 * self.metrics["alerts"]["threshold"])}
