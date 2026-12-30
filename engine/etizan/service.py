"""منطق التطبيق: ما يراه المستخدم في ساعته، وما يحدث عند القرار وعند مرور الوقت.

بيانات المستشفى مسجلة سلفًا دون تدخل. بعد اعتماد قرار نطرح من المسجل ما يخففه القرار في المحاكي،
فيبقى المسجل نفسه هو مسار «دون تدخل»، ويبقى ما بعد القرار تقديرًا موسومًا بأنه محاكاة."""
from __future__ import annotations

import csv
import io
import json

import numpy as np

from .config import DEPARTMENTS, KEYS
from .engine import Engine, status
from .simulate import ACTIONS, HORIZON, Scenario
from .store import Store

DEMO_START = "2026-11-08 16:00"
MAX_HOURS = 24 * 7
ROLES = {"manager": "مدير المناوبة", "supervisor": "رئيس قسم أو مشرف", "executive": "المدير التنفيذي للتشغيل", "quality": "محلل الجودة"}
CAN = {"decide": {"manager"}, "task": {"manager", "supervisor"}, "clock": {"manager"}}
SYSTEM = "النظام"
BY_KEY = {a.key: a for a in ACTIONS}


class Refused(Exception):
    def __init__(self, message: str, code: int = 409): super().__init__(message); self.code = code


class Service:
    def __init__(self, engine: Engine, store: Store):
        self.engine, self.store, self.start = engine, store, engine.index(DEMO_START)

    def clock(self, t: float) -> str:
        return f"{self.engine.panel.index[int(t)]:%H}:{round(t % 1 * 60):02d}"

    def now(self, room: str) -> int:
        t = self.store.now(room)
        if t is None: raise Refused("انتهت الجلسة. ادخل من جديد.", 401)
        return t

    # ---- القرار القائم وأثره
    def active(self, room: str, t: int) -> dict | None:
        return next((d for d in self.store.decisions(room) if d["verdict"] == "approved" and d["t"] <= t < d["t"] + HORIZON), None)

    def relief(self, room: str) -> dict[int, int]:
        out: dict[int, int] = {}
        for d in self.store.decisions(room):
            if d["verdict"] == "approved":
                for h, n in enumerate(self.engine.relief(d["t"], tuple(d["action"].split("+"))), 1): out[d["t"] + h] = n
        return out

    def ahead(self, room: str, t: int) -> tuple[int, ...]:
        """ما يخففه القرار القائم في الساعات الثماني القادمة."""
        r = self.relief(room) if self.active(room, t) else {}
        out = tuple(r.get(t + h, 0) for h in range(1, HORIZON + 1))
        return out if any(out) else ()

    def ed_actual(self, room: str, ts: np.ndarray) -> np.ndarray:
        r = self.relief(room)
        return np.maximum(0, self.engine.panel.demand[ts, 0] - np.array([r.get(int(x), 0) for x in ts])).astype(int)

    # ---- الشاشات
    def series(self, room: str, t: int, dept: int = 0, ahead: int = HORIZON, back: int = 8) -> list[dict]:
        p, f = self.engine.panel, self.engine.forecast(t)
        r = self.relief(room) if dept == 0 else {}
        out = []
        for x in range(t - back, t + 1):
            out.append({"time": self.clock(x), "actual": int(max(0, p.demand[x, dept] - r.get(x, 0))), "capacity": int(p.capacity[x, dept])})
        for h in range(1, ahead + 1):
            q = np.maximum(0, f["q"][h - 1, dept] - r.get(t + h, 0))
            out.append({"time": self.clock(t + h), "low": round(float(q[0]), 1), "mid": round(float(q[1]), 1), "high": round(float(q[2]), 1), "capacity": int(f["cap"][h - 1, dept])})
        return out

    def now_view(self, room: str) -> dict:
        t = self.now(room); e = self.engine
        snap, active = e.snapshot(t), self.active(room, t)
        series = self.series(room, t)
        if active:
            ed = snap["departments"][0]; ed["patients"] = series[8]["actual"]
            load = [x["mid"] / x["capacity"] for x in series[9:]]
            ed["load_pct"], ed["peak_pct"], ed["peak_at"] = round(100 * ed["patients"] / ed["capacity"]), round(100 * max(load)), series[9 + int(np.argmax(load))]["time"]
            ed["status"] = status(max(*load, ed["patients"] / ed["capacity"]))
        return {"time": snap["time"], "series": series, "departments": snap["departments"], "waiting_for_bed": snap["ed_waiting_for_bed"], "alert": self.alert(room, t), "active": self._decision(active) if active else None,
                "open_tasks": sum(x["done"] is None for x in self.tasks(room)), "honesty": {k: v for k, v in self.honesty(t).items() if k != "rows"}}

    def alert(self, room: str, t: int) -> dict | None:
        """تنبيه واحد للطوارئ، بصيغة احتمال. يصمت ما دام قرار قائمًا، فالمتابعة عندها من المهام."""
        if self.active(room, t): return None
        o = self.engine.options(t)
        risk = 100 - o["without_action"]["success_pct"]
        if self.engine.departments(t)[0]["highest_hourly_risk_pct"] < 100 * self.engine.metrics["alerts"]["threshold"]: return None
        best = next((x for x in o["options"] if x["feasible"] and x["gain_points"] >= 5), None)
        breach = o["expected_breach_in_hours"]
        return {"level": "likely" if risk >= 60 else "watch", "risk_pct": risk, "breach_at": self.clock(t + breach) if breach else None, "constraint": o["binding_constraint"],
                "best": {"name": best["name"], "success_pct": best["success_pct"], "start_by": self.clock(t + best["minutes_left_to_start"] / 60) if best["minutes_left_to_start"] is not None else None, "minutes_left": best["minutes_left_to_start"]} if best else None}

    def flow(self, room: str) -> dict:
        t = self.now(room); e = self.engine; p, w = e.panel, e.wide
        day = np.arange(t - 23, t + 1)
        rows = []
        for i, k in enumerate(KEYS):
            unit = DEPARTMENTS[k].per_nurse
            rows.append({"key": k, "name": DEPARTMENTS[k].name, "arrivals_24h": int(w["arrivals"][k].to_numpy()[day].sum()), "departures_24h": int(w["departures"][k].to_numpy()[day].sum()), "waiting_for_bed": int(p.boarding[t, i]),
                         "staff": int(p.staff[t, i]), "rostered": int(p.rostered[t, i]), "unit": "جهاز" if k == "radiology" else "ممرض", "covers": unit, "beds": DEPARTMENTS[k].beds, "capacity": int(p.capacity[t, i]), "lost": int(DEPARTMENTS[k].beds - p.capacity[t, i])})
        a, d = w["arrivals"]["ed"].to_numpy(), w["departures"]["ed"].to_numpy()
        return {"time": self.clock(t), "departments": rows, "constraint": e.options(t)["binding_constraint"], "ed_hours": [{"time": self.clock(x), "arrivals": int(a[x]), "departures": int(d[x])} for x in day[-12:]]}

    def honesty(self, t: int, dept: int = 0, ahead: int = 4) -> dict:
        """ما توقعناه قبل 4 ساعات لكل ساعة من آخر 24، مقابل المسجل دون تدخل."""
        rows = []
        for x in range(t - 23, t + 1):
            origin = x - ahead
            if origin < self.engine.index("2026-09-01 00:00"): continue
            q, y = self.engine.forecast(origin)["q"][ahead - 1, dept], self.engine.panel.demand[x, dept]
            rows.append({"time": self.clock(x), "low": round(float(q[0])), "mid": round(float(q[1])), "high": round(float(q[2])), "actual": int(y), "inside": bool(round(float(q[0])) <= y <= round(float(q[2])))})
        return {"ahead": ahead, "hits": sum(r["inside"] for r in rows), "total": len(rows), "rows": rows}

    def forecast(self, room: str, dept: str) -> dict:
        if dept not in KEYS: raise Refused("القسم غير معروف", 404)
        t, i = self.now(room), KEYS.index(dept)
        return {"dept": dept, "name": DEPARTMENTS[dept].name, "series": self.series(room, t, i, 24, 12), "reasons": self.engine.reasons(t, i), "honesty": self.honesty(t, i), "metrics": self.engine.metrics["departments"][dept]}

    # ---- القرارات والمهام
    def _decision(self, d: dict) -> dict:
        return {"id": d["id"], "at": self.clock(d["t"]), "action": d["action"], "name": d["name"], "verdict": d["verdict"], "reason": d["reason"], "by": ROLES[d["role"]], "facts": d["facts"], "until": self.clock(d["t"] + HORIZON)}

    def tasks(self, room: str) -> list[dict]:
        t = self.now(room)
        return [{"id": r["id"], "decision": r["decision"], "title": r["title"], "owner": r["owner"], "due": self.clock(r["due"]), "done": None if r["done"] is None else self.clock(r["done"]), "late": r["done"] is None and r["due"] <= t, "escalated": bool(r["escalated"])}
                for r in self.store.all("SELECT * FROM tasks WHERE room=? ORDER BY done IS NOT NULL, due", room)]

    def decisions_view(self, room: str) -> dict:
        t = self.now(room); relief = self.ahead(room, t); active = self.active(room, t)
        # مع قرار قائم لا يُعتمد غيره، فلا نحسب خيارات لن تُعرض
        o = {"without_action": self.engine.outlook(t, relief), "options": [], "expected_breach_in_hours": None, "binding_constraint": None, "runs": 200} if active else self.engine.options(t, relief=relief)
        judged = {d["action"]: d["verdict"] for d in self.store.decisions(room) if d["t"] == t}
        opts = [{k: v for k, v in x.items()} | {"start_by": self.clock(t + x["minutes_left_to_start"] / 60) if x["minutes_left_to_start"] is not None else None, "verdict": judged.get(x["key"])} for x in o["options"]]
        breach = o["expected_breach_in_hours"]
        return {"time": self.clock(t), "alert": self.alert(room, t), "active": self._decision(active) if active else None, "without_action": o["without_action"], "breach_at": self.clock(t + breach) if breach else None, "constraint": o["binding_constraint"], "runs": o["runs"], "options": opts,
                "tasks": self.tasks(room), "history": [self._decision(d) for d in self.store.decisions(room)], "log": [{"time": self.clock(r["t"]), "actor": r["actor"], "kind": r["kind"], "text": r["text"]} for r in self.store.all("SELECT * FROM log WHERE room=? ORDER BY id DESC LIMIT 60", room)]}

    def decide(self, room: str, role: str, action: str, verdict: str, reason: str) -> dict:
        t, reason = self.now(room), reason.strip()
        if verdict == "rejected" and len(reason) < 3: raise Refused("اكتب سبب الرفض، فهو يحسّن الاقتراحات لاحقًا.", 422)
        option = next((x for x in self.engine.options(t)["options"] if x["key"] == action), None)
        if option is None: raise Refused("تغيّرت الخيارات. حدّث الصفحة.", 404)
        if verdict == "approved" and not option["feasible"]: raise Refused(f"لا يمكن اعتماده: {option['why_not']}.")
        facts = {k: option[k] for k in ("success_pct", "gain_points", "effect_minutes", "minutes_left_to_start", "peak_patients")} | {"without_action_pct": self.engine.options(t)["without_action"]["success_pct"]}
        relief = self.engine.relief(t, tuple(action.split("+"))) if verdict == "approved" else None      # يُحسب قبل قفل الكتابة
        with self.store.write() as db:
            if relief is not None and self.active(room, t): raise Refused("يوجد قرار قائم. انتظر انتهاء أثره أو راجع مهامه.")
            if db.execute("SELECT 1 FROM decisions WHERE room=? AND t=? AND action=?", (room, t, action)).fetchone(): raise Refused("سُجّل رأيك في هذا الخيار من قبل.")
            row = db.execute("INSERT INTO decisions(room,t,action,name,verdict,reason,role,facts) VALUES(?,?,?,?,?,?,?,?)", (room, t, action, option["name"], verdict, reason, role, json.dumps(facts))).lastrowid
            self.store.note(db, room, t, ROLES[role], verdict, ("اعتمد" if verdict == "approved" else "رفض") + f": {option['name']}" + (f". السبب: {reason}" if reason else ""))
            if verdict == "approved":
                for key in action.split("+"):
                    a = BY_KEY[key]; left = option["minutes_left_to_start"]
                    due = t + (min(60, max(0, left)) if left is not None else 60) / 60
                    db.execute("INSERT INTO tasks(room,decision,title,owner,due) VALUES(?,?,?,?,?)", (room, row, a.name, a.owner, due))
                    self.store.note(db, room, t, SYSTEM, "task", f"أُرسلت مهمة إلى {a.owner}: {a.name}. البدء قبل {self.clock(due)}")
        return self.decisions_view(room)

    def finish(self, room: str, role: str, task: int) -> dict:
        t = self.now(room)
        with self.store.write() as db:
            r = db.execute("SELECT * FROM tasks WHERE room=? AND id=?", (room, task)).fetchone()
            if r is None: raise Refused("المهمة غير موجودة", 404)
            if r["done"] is None:
                db.execute("UPDATE tasks SET done=? WHERE id=?", (t, task)); self.store.note(db, room, t, ROLES[role], "done", f"أُنجزت: {r['title']}")
        return self.decisions_view(room)

    # ---- الأتمتة: قواعد ثابتة تعمل مع مرور كل ساعة
    def advance(self, room: str, hours: int) -> dict:
        t0 = self.now(room)
        if t0 + hours > self.start + MAX_HOURS: raise Refused("انتهت فترة العرض. أعد السيناريو إلى بدايته.")
        for t in range(t0 + 1, t0 + hours + 1):
            alert = self.alert(room, t)          # حساب طويل، فيتم قبل قفل الكتابة
            with self.store.write() as db:
                if db.execute("UPDATE rooms SET t=? WHERE id=? AND t=?", (t, room, t - 1)).rowcount == 0: raise Refused("تغيّر الوقت من نافذة أخرى. حدّث الصفحة.")
                for r in db.execute("SELECT * FROM tasks WHERE room=? AND done IS NULL", (room,)).fetchall():
                    if r["due"] <= t and not r["reminded"]:
                        db.execute("UPDATE tasks SET reminded=1 WHERE id=?", (r["id"],)); self.store.note(db, room, t, SYSTEM, "remind", f"تذكير إلى {r['owner']}: {r['title']}")
                    elif r["due"] + 1 <= t and not r["escalated"]:
                        db.execute("UPDATE tasks SET escalated=1 WHERE id=?", (r["id"],)); self.store.note(db, room, t, SYSTEM, "escalate", f"تصعيد إلى مدير المناوبة: تأخر {r['owner']} في «{r['title']}»")
                last = db.execute("SELECT t FROM log WHERE room=? AND kind='alert' ORDER BY id DESC LIMIT 1", (room,)).fetchone()
                if alert and alert["risk_pct"] >= 50 and (last is None or t - last["t"] >= 4):       # سبب واحد كل 4 ساعات على الأكثر
                    self.store.note(db, room, t, SYSTEM, "alert", f"ترقّب: احتمال تجاوز الطوارئ {alert['risk_pct']}%. القيد الحاكم: {alert['constraint']}")
        return self.now_view(room)

    def for_assistant(self, room: str) -> tuple[int, tuple[int, ...], dict]:
        """الوضع كما يراه المستخدم على الشاشة، ومعه القرار القائم إن وُجد."""
        v, t = self.now_view(room), self.now(room); d = v["active"]
        return t, self.ahead(room, t), {"departments": v["departments"], "active_decision": {"actions": d["action"].split("+"), "name": d["name"], "approved_at": d["at"], "effect_until": d["until"]} if d else None, "open_tasks": v["open_tasks"]}

    def reset(self, room: str) -> dict:
        self.store.reset(room, self.start); return self.now_view(room)

    # ---- المحاكاة والأثر
    def simulate(self, room: str, surge_pct: int, absence_pct: int, imaging_down: bool, closed_beds: int) -> dict:
        t = self.now(room); d = self.active(room, t); taken = tuple(d["action"].split("+")) if d else ()
        o = self.engine.options(t, Scenario(surge=1 + surge_pct / 100, absence=absence_pct / 100, imaging_down=imaging_down, closed_beds=closed_beds), relief=self.ahead(room, t), taken=taken)
        calm = self.engine.options(t, relief=self.ahead(room, t))["without_action"]
        return {k: v for k, v in o.items() if k != "crisis"} | {"calm": calm, "hours": [self.clock(t + h) for h in range(1, HORIZON + 1)], "breach_at": self.clock(t + o["expected_breach_in_hours"]) if o["expected_breach_in_hours"] else None}

    def impact(self, room: str) -> dict:
        """المسجل دون تدخل مقابل المسار المقدّر بعد القرار، للساعات التي مضت فقط."""
        t, p = self.now(room), self.engine.panel
        first = self.start - 4
        ts = np.arange(min(first, t), t + 1)
        after = self.ed_actual(room, ts)
        rows = [{"time": self.clock(x), "recorded": int(p.demand[x, 0]), "after": int(a), "capacity": int(p.capacity[x, 0])} for x, a in zip(ts, after)]
        live = [r for x, r in zip(ts, rows) if x > self.start]
        kpi = lambda k: {"peak": max((r[k] for r in live), default=None), "hours_over": sum(r[k] > r["capacity"] for r in live), "patient_hours_over": sum(max(0, r[k] - r["capacity"]) for r in live)}
        approved = [self._decision(d) for d in self.store.decisions(room) if d["verdict"] == "approved"]
        return {"rows": rows, "hours_elapsed": t - self.start, "without": kpi("recorded"), "with": kpi("after"), "decisions": approved, "tasks_done": sum(x["done"] is not None for x in self.tasks(room)), "tasks_total": len(self.tasks(room))}

    def report_csv(self, room: str) -> str:
        i = self.impact(room); out = io.StringIO(); w = csv.writer(out)
        w.writerow(["الساعة", "المسجل دون تدخل", "بعد القرار (محاكاة)", "الطاقة"])
        for r in i["rows"]: w.writerow([r["time"], r["recorded"], r["after"], r["capacity"]])
        w.writerow([]); w.writerow(["وقت القرار", "الحكم", "الإجراء", "السبب"])
        for d in reversed(self.store.decisions(room)): w.writerow([self.clock(d["t"]), "اعتماد" if d["verdict"] == "approved" else "رفض", d["name"], safe_cell(d["reason"])])
        w.writerow([]); w.writerow(["بيانات اصطناعية، لا تصلح لقرار حقيقي"])
        return "\ufeff" + out.getvalue()


def safe_cell(text: str) -> str:
    """يمنع تنفيذ نص المستخدم كمعادلة عند فتح الملف في إكسل."""
    return "'" + text if text[:1] in "=+-@\t\r" else text
