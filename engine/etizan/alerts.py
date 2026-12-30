"""قواعد التنبيه. النموذج يعطي الاحتمال، والقاعدة الثابتة تقرر متى ننبه."""
from __future__ import annotations

import numpy as np

WINDOW, GAP, MIN_HOURS = 8, 3, 2   # ننظر 8 ساعات للأمام، وندمج ما تفصله 3 ساعات، والتجاوز المعتد به ساعتان فأكثر


def episodes(flags: np.ndarray, gap: int = GAP, minimum: int = 1) -> list[tuple[int, int]]:
    """فترات متصلة [بداية، نهاية] بعد دمج الفجوات القصيرة."""
    out: list[list[int]] = []
    for i in np.flatnonzero(flags):
        if out and i - out[-1][1] <= gap: out[-1][1] = int(i)
        else: out.append([int(i), int(i)])
    return [(a, b) for a, b in out if flags[a:b + 1].sum() >= minimum]


def score(prob: np.ndarray, over: np.ndarray, threshold: float) -> dict:
    """prob[t] أعلى احتمال تجاوز خلال النافذة كما حُسب في t. over[t] هل تجاوز القسم طاقته في t."""
    events = episodes(over, minimum=MIN_HOURS)
    fire = (prob >= threshold) & ~over
    alerts = episodes(fire)
    leads = []
    for start, _ in events:
        hit = [a for a, b in alerts if a < start and b >= start - WINDOW]
        if hit: leads.append(min(WINDOW, start - hit[-1]))   # ما قبل النافذة لم يكن عن هذا التجاوز
    starts = np.array([s for s, _ in events])
    good = sum(bool(len(starts)) and bool(((starts > a) & (starts <= b + WINDOW)).any()) for a, b in alerts)
    return {"events": len(events), "caught": len(leads), "alerts": len(alerts), "true_alerts": int(good), "leads": leads, "hours_on": int(fire.sum()), "hours": int((~over).sum())}


def merge(parts: list[dict]) -> dict:
    s = {k: sum(p[k] for p in parts) for k in ("events", "caught", "alerts", "true_alerts", "hours_on", "hours")}
    leads = [x for p in parts for x in p["leads"]]
    return s | {"recall": s["caught"] / max(1, s["events"]), "precision": s["true_alerts"] / max(1, s["alerts"]), "share_on": s["hours_on"] / max(1, s["hours"]), "median_lead": float(np.median(leads)) if leads else 0.0}
