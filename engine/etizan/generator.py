"""مولّد البيانات الاصطناعية.

يحاكي المستشفى مريضًا مريضًا بخطوة ساعة: الطوارئ تغذي التنويم والعناية، وامتلاء التنويم يحبس المرضى في الطوارئ.
الصدمات (تدفق مفاجئ، تعطل جهاز، موجات غياب) تقع عشوائيًا وتُحفظ في ملف منفصل لا يقرؤه النموذج."""
from __future__ import annotations

import heapq
from collections import deque

import numpy as np
import pandas as pd

from .config import DEPARTMENTS, HOLIDAYS, HOURS, KEYS, RAMADAN, START, effective_capacity, in_ranges, shift_of

_ED = np.array([4.2, 3.4, 2.8, 2.3, 2.0, 2.2, 3.0, 4.6, 6.8, 8.6, 9.6, 9.8, 9.2, 8.6, 8.2, 8.0, 8.4, 9.0, 9.6, 10.2, 10.4, 9.6, 7.8, 5.8])
_ED_RAMADAN = np.array([10.2, 9.8, 8.6, 6.4, 4.4, 3.2, 2.6, 2.8, 3.6, 5.0, 6.2, 7.0, 7.4, 7.6, 7.4, 6.6, 5.4, 4.0, 4.6, 8.4, 11.0, 12.0, 12.0, 11.2])
_CLINIC = {8: .55, 9: .9, 10: 1.0, 11: .98, 12: .7, 13: .85, 14: .8, 15: .5}
_CLINIC_RAMADAN = {10: .8, 11: .95, 12: .9, 13: .8, 14: .5}
_DOW = np.array([1.02, .99, .98, 1.0, .90, 1.0, 1.10])  # الاثنين أولًا، والأحد ذروة الأسبوع


def generate(seed: int = 7) -> tuple[pd.DataFrame, pd.DataFrame]:
    rng = np.random.default_rng(seed)
    times = pd.date_range(START, periods=HOURS, freq="h")
    shocks: list[dict] = []

    # الصدمات المخفية
    surge, outage = np.ones(HOURS), np.zeros(HOURS, int)
    for _ in range(rng.poisson(16)):
        t, length, size = int(rng.integers(HOURS)), int(rng.integers(3, 8)), float(rng.uniform(1.5, 2.2))
        surge[t:t + length] = size
        shocks.append({"time": times[t], "kind": "surge", "hours": length, "size": round(size, 2)})
    for _ in range(rng.poisson(20)):
        t, length = int(rng.integers(HOURS)), int(rng.integers(4, 30))
        outage[t:t + length] = 1
        shocks.append({"time": times[t], "kind": "imaging_outage", "hours": length, "size": 1})

    level, absence_wave, staff = 0.0, 0.0, {}
    ed: list[tuple[float, int]] = []            # (وقت انتهاء العلاج، الوجهة: 0 خروج، 1 تنويم، 2 عناية)
    ward: list[float] = []
    icu: list[float] = []
    to_ward: deque[int] = deque()
    to_icu: deque[int] = deque()
    backlog = 0
    rows = []

    def stay_end(t: int, mean_days: float, shape: float) -> float:
        """الخروج يتركز نهارًا ويقل في الجمعة والسبت."""
        day = t // 24 + max(1, round(rng.gamma(shape, mean_days / shape)))
        if times[min(day * 24, HOURS - 1)].day_of_week in (4, 5) and rng.random() < .38:
            day += 1
        return day * 24 + float(np.clip(rng.normal(13.5, 2.4), 8, 20))

    for _ in range(104):
        heapq.heappush(ward, stay_end(int(rng.integers(0, 24)), 2.4, 1.4))
    for _ in range(14):
        heapq.heappush(icu, stay_end(0, 2.6, 1.4))

    for t, ts in enumerate(times):
        day, hour, dow = ts.date(), ts.hour, ts.day_of_week
        ramadan, holiday, weekend = in_ranges(day, RAMADAN), in_ranges(day, HOLIDAYS), dow in (4, 5)
        flu = max(0.0, np.cos(2 * np.pi * (ts.day_of_year - 10) / 365.25))
        level = .985 * level + rng.normal(0, .017)

        if t == 0 or hour in (7, 15, 23):
            absence_wave = .9 * absence_wave + rng.normal(0, .012)
            p_abs = float(np.clip(.045 + .03 * flu + absence_wave + (.02 if holiday else 0), .01, .3))
            s = shift_of(hour)
            for k, d in DEPARTMENTS.items():
                staff[k] = int(rng.binomial(d.roster[s], 1 - p_abs)) if k != "radiology" else d.roster[s]
        staff["radiology"] = DEPARTMENTS["radiology"].roster[shift_of(hour)] - int(outage[t])
        cap = {k: effective_capacity(d, staff[k]) for k, d in DEPARTMENTS.items()}

        # خروج المرضى
        out = dict.fromkeys(KEYS, 0)
        while ward and ward[0] <= t:
            heapq.heappop(ward); out["ward"] += 1
        while icu and icu[0] <= t:
            heapq.heappop(icu); out["icu"] += 1
        while ed and ed[0][0] <= t:
            _, dest = heapq.heappop(ed)
            if dest == 1: to_ward.append(t)
            elif dest == 2: to_icu.append(t)
            else: out["ed"] += 1
        # النقل من الطوارئ حسب الأسرّة الشاغرة
        arrivals = dict.fromkeys(KEYS, 0)
        for queue, beds, key, mean in ((to_icu, icu, "icu", 3.1), (to_ward, ward, "ward", 3.0)):
            while queue and len(beds) < cap[key]:
                queue.popleft(); heapq.heappush(beds, stay_end(t, mean, 1.5))
                arrivals[key] += 1; out["ed"] += 1

        # الدخول المجدول
        if not weekend and not holiday and 7 <= hour <= 11 and dow != 3:
            for _ in range(rng.poisson(1.75 * (.6 if ramadan else 1))):
                if len(ward) < cap["ward"]:
                    heapq.heappush(ward, stay_end(t, 2.4, 1.6)); arrivals["ward"] += 1

        # الطوارئ
        present = len(ed) + len(to_ward) + len(to_icu)
        profile = _ED_RAMADAN if ramadan else _ED
        lam = 152 * profile[hour] / profile.sum() * _DOW[dow] * (1 + .17 * flu) * (.86 if holiday else 1) * np.exp(level) * surge[t]
        n = int(rng.poisson(lam)); arrivals["ed"] = n
        crowd = max(0.0, present / cap["ed"] - .8)
        slow = (1 + .35 * crowd) * (1 + .18 * outage[t]) * (1 + .05 * max(0, 10 - staff["ed"]))
        for _ in range(n):
            u = rng.random()
            dest = 2 if u < .021 else 1 if u < .190 else 0
            mean = (4.6 if dest else 2.9) * slow
            heapq.heappush(ed, (t + max(.5, rng.gamma(2.4, mean / 2.4)), dest))

        # العيادات والأشعة
        open_now = (_CLINIC_RAMADAN if ramadan else _CLINIC).get(hour, 0) if not weekend and not holiday else 0
        clinic = int(rng.binomial(56, min(1, open_now * .84 * np.exp(level * .4)))) + (int(rng.poisson(2.2)) if open_now else 0)
        arrivals["clinics"], out["clinics"] = clinic, clinic
        orders = int(rng.binomial(n, .5) + rng.poisson(len(ward) * (.055 if 8 <= hour <= 16 else .016)) + rng.binomial(clinic, .13))
        imaging = backlog + orders
        served = int(min(imaging, cap["radiology"])); backlog = imaging - served
        arrivals["radiology"], out["radiology"] = orders, served

        boarding = len(to_ward) + len(to_icu)
        demand = {"ed": len(ed) + boarding, "ward": len(ward) + len(to_ward), "icu": len(icu) + len(to_icu), "clinics": clinic, "radiology": imaging}
        for k in KEYS:
            rows.append((ts, k, demand[k], arrivals[k], out[k], {"ed": boarding, "ward": len(to_ward), "icu": len(to_icu)}.get(k, 0),
                         staff[k], DEPARTMENTS[k].roster[shift_of(hour)], cap[k]))

    df = pd.DataFrame(rows, columns=["time", "dept", "demand", "arrivals", "departures", "boarding", "staff", "rostered", "capacity"])
    return df, pd.DataFrame(shocks).sort_values("time").reset_index(drop=True)

