"""يسجّل ردود الخادم لسيناريو العرض، لتعمل الواجهة دون خادم (نسخة المراجعة والنسخة الاحتياطية للعرض).

    python -m etizan.record ../web/public-recorded/recorded.json

كل رقم هنا خرج من الخدمة نفسها. المسجل: ثماني ساعات دون قرار، وبعد اعتماد أي خيار ممكن في الساعات الثلاث الأولى."""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HOURS, DECIDE_UNTIL = 8, 2
CRISES = {"surge": dict(surge_pct=60, absence_pct=0, imaging_down=False, closed_beds=0), "absence": dict(surge_pct=0, absence_pct=25, imaging_down=False, closed_beds=0),
          "imaging": dict(surge_pct=0, absence_pct=0, imaging_down=True, closed_beds=0), "ward": dict(surge_pct=0, absence_pct=0, imaging_down=False, closed_beds=30)}
_service = None


def service():
    global _service
    if _service is None:
        from .engine import Engine
        from .service import Service
        from .store import Store
        _service = Service(Engine(), Store(":memory:"))
    return _service


def crises(job: tuple[int, str, int]) -> tuple[str, dict]:
    """الأزمات الأربع في ساعة واحدة، والقرار القائم محسوب."""
    at, action, h = job
    s, room = service(), f"crisis-{at}-{action}-{h}"
    s.store.open_room(room, s.start + at)
    if action: s.decide(room, "manager", action, "approved", "")
    with s.store.write() as db: db.execute("UPDATE rooms SET t=? WHERE id=?", (s.start + h, room))
    return key(h, at, action), {json.dumps(c, sort_keys=True): s.simulate(room, **c) for c in CRISES.values()}


def key(h: int, at: int, action: str) -> str: return f"{h}|{f'{at}:{action}' if action else ''}"


def track(job: tuple[int, str]) -> list[dict]:
    """مسار كامل: يعتمد خيارًا في ساعة (أو لا يعتمد)، ثم يمر على الساعات حتى النهاية."""
    from .assistant import rule_based
    from .config import KEYS
    at, action = job
    s, room = service(), f"{job[0]}-{job[1]}"
    s.store.open_room(room, s.start)
    out = []
    for h in range(HOURS + 1):
        if h: s.advance(room, 1)
        if action and h == at: s.decide(room, "manager", action, "approved", "")
        if action and h < at: continue
        d = s.decisions_view(room)
        if d["active"]: d["options"] = []
        t, relief, context = s.for_assistant(room)
        row = {"key": key(h, at, action), "now": s.now_view(room), "flow": s.flow(room), "decisions": d, "impact": s.impact(room), "answer": rule_based(s.engine, t, "", relief, context).__dict__}
        row |= {f"forecast/{k}": s.forecast(room, k) for k in KEYS}
        out.append(row)
    return out


def options_at(h: int) -> list[tuple[int, str]]:
    s = service()
    return [(h, o["key"]) for o in s.engine.options(s.start + h)["options"] if o["feasible"]]


def main(path: Path) -> None:
    for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"): os.environ.setdefault(v, "1")
    with ProcessPoolExecutor(4) as pool:
        ways = [x for xs in pool.map(options_at, range(DECIDE_UNTIL + 1)) for x in xs]
        best = ways[0]
        tracks = pool.map(track, [(0, "")] + ways)
        extra = dict(pool.map(crises, [(*w, h) for w in ((0, ""), best) for h in range(HOURS + 1)]))
        rows = [r | ({"crises": extra[r["key"]]} if r["key"] in extra else {}) for rs in tracks for r in rs]
    model = service().engine.metrics
    path.parent.mkdir(parents=True, exist_ok=True)
    # الأجزاء المتطابقة بين الحالات تُخزَّن مرة واحدة ويُشار إليها برقمها
    parts, index, states = [], {}, {}
    def ref(x):
        k = json.dumps(x, ensure_ascii=False, separators=(",", ":"))
        if k not in index: index[k] = len(parts); parts.append(k)
        return index[k]
    for r in rows: states[r.pop("key")] = {k: ({a: ref(b) for a, b in v.items()} if k == "crises" else ref(v)) for k, v in r.items()}
    states["model"] = {"model": ref(model)}
    path.write_text("[" + ",\n".join([json.dumps(states, separators=(",", ":"))] + parts) + "]", "utf-8")
    print(f"{len(rows)} حالة، {len(parts)} جزءًا، {path.stat().st_size / 1e6:.1f} م.ب")


if __name__ == "__main__": main(Path(sys.argv[1]))
