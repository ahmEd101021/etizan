"""واجهة المحرك: تجمع التنبؤ والقاعدة والمحاكي في لقطة واحدة تستعملها الشاشات والمساعد."""
from __future__ import annotations

import json
from dataclasses import asdict
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

from .config import CALIB_END, DEPARTMENTS, KEYS, TRAIN_END
from .features import FEATURES, NAMES, Panel, wide
from .forecast import CALIB_DAYS, Forecaster, exceed_probability, widen
from .generator import generate
from .simulate import ACTIONS, CONSTRAINTS, HORIZON, Flow, Scenario, State, anchor, binding_constraint, run, with_action

ARTIFACTS = Path(__file__).resolve().parents[1] / "artifacts"


def status(load: float) -> str:
    return "يتجاوز" if load > 1 else "ترقّب" if load > .9 else "متزن" if load >= .8 else "طاقة متاحة"


class Engine:
    def __init__(self, df: pd.DataFrame | None = None, artifacts: Path = ARTIFACTS):
        df = generate()[0] if df is None else df
        self.panel, self.wide = Panel(df), wide(df)
        self.model = Forecaster.load(artifacts / "model")
        self.metrics = json.loads((artifacts / "metrics.json").read_text())
        self.flow = Flow.fit(df[df.time < TRAIN_END])

    def index(self, when: str) -> int:
        """موضع الساعة المطلوبة. لا يقبل فترة التدريب، ولا آخر يوم لأن توقعه لا يكتمل."""
        t = self.panel.index.get_loc(pd.Timestamp(when))
        if not self.panel.index.get_loc(pd.Timestamp(CALIB_END)) <= t < len(self.panel.index) - 24:
            raise ValueError("اختر ساعة من فترة الاختبار")
        return t

    @lru_cache(maxsize=64)
    def forecast(self, t: int) -> dict:
        p = self.panel
        week = t - (t - p.index.get_loc(pd.Timestamp(CALIB_END))) % 168
        past = np.arange(week - CALIB_DAYS * 24, week, 6)       # أخطاء ماضية فقط لضبط النطاق
        x, m = p.build(np.append(past, t))
        goal = m["t"] + m["h"]
        y = np.where(goal < week, p.load[np.minimum(goal, week - 1), m["d"]], np.nan)
        q = widen(self.model.raw(x), y, today=np.where(m["t"] == t, week, -1), **m)
        now = m["t"] == t
        m = {k: v[now] for k, v in m.items()}
        cap = p.expected_capacity(**m)
        shape = lambda v: v.reshape(24, len(KEYS))
        prob = np.where(p.rostered[t + m["h"], m["d"]] > 0, exceed_probability(q[now], cap / p.beds[m["d"]]), 0)
        return {"q": q[now].reshape(24, len(KEYS), 3) * p.beds[None, :, None], "cap": shape(cap), "prob": shape(prob), "x": x[now].reshape(24, len(KEYS), -1)}

    @lru_cache(maxsize=64)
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

    def options(self, t: int, crisis: Scenario = Scenario(), runs: int = 200) -> dict:
        """يجرّب «دون تدخل» وكل إجراء على المرضى الافتراضيين أنفسهم، ويرتبها بالنجاح."""
        s, off = self._base(t)
        base = run(s, self.flow, crisis, runs, offset=off)
        over = np.flatnonzero(base.median > base.capacity)
        breach = int(over[0]) + 1 if len(over) else None
        clinics_open = self.panel.capacity[t, KEYS.index("clinics")] > 0
        rows = []
        for a in ACTIONS:
            r = run(s, self.flow, with_action(crisis, a), runs, offset=off)
            ok, why = True, ""
            if a.key == "divert" and not clinics_open: ok, why = False, "العيادات مغلقة"
            elif breach and a.effect_minutes > breach * 60: ok, why = False, "أثره يبدأ بعد التجاوز المتوقع"
            rows.append({"key": a.key, "name": a.name, "owner": a.owner, "success_pct": round(100 * r.success), "gain_points": round(100 * (r.success - base.success)), "effect_minutes": a.effect_minutes,
                         "minutes_left_to_start": breach * 60 - a.effect_minutes if breach and ok else None, "peak_patients": int(r.median.max()), "feasible": ok, "why_not": why, "path": [int(x) for x in r.median]})
        rows.sort(key=lambda r: (not r["feasible"], -r["success_pct"], r["effect_minutes"]))
        key, _ = binding_constraint(s, self.flow, crisis, runs, offset=off)
        return {"runs": runs, "horizon_hours": HORIZON, "without_action": {"success_pct": round(100 * base.success), "peak_patients": int(base.median.max()), "path": [int(x) for x in base.median]},
                "capacity": [int(c) for c in base.capacity], "expected_breach_in_hours": breach, "binding_constraint": CONSTRAINTS[key], "options": rows, "crisis": asdict(crisis)}

    def snapshot(self, t: int) -> dict:
        return {"time": f"{self.panel.index[t]:%Y-%m-%d %H:%M}", "data": "بيانات اصطناعية", "departments": self.departments(t), "ed_waiting_for_bed": int(self.panel.boarding[t, 0]),
                "ed_forecast_reasons": self.reasons(t), "watch_threshold_pct": round(100 * self.metrics["alerts"]["threshold"])}
