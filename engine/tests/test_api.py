from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from etizan.api import create_app
from etizan.assistant import Assistant
from etizan.store import Store


@pytest.fixture(scope="session")
def app(engine):
    import os; os.environ.pop("GEMINI_API_KEY", None)
    return create_app(engine, Store(), Assistant(engine))


@pytest.fixture
def user(app):
    c = TestClient(app); assert c.post("/api/session", json={"role": "manager"}).status_code == 200
    return c


def best(c): return next(o for o in c.get("/api/decisions").json()["options"] if o["feasible"])


def test_everything_needs_a_session(app):
    c = TestClient(app)
    for path in ("now", "flow", "forecast/ed", "decisions", "impact", "report.csv", "model", "me"): assert c.get(f"/api/{path}").status_code == 401, path
    for path in ("clock", "reset", "decisions", "simulate", "assistant", "tasks/1/done"): assert c.post(f"/api/{path}", json={"hours": 1, "action": "x", "verdict": "approved", "question": "x"}).status_code in (401, 422), path


def test_forged_cookie_is_rejected(app, user):
    room, role, mark = user.cookies["etizan"].split(".")
    for bad in (f"{room}.executive.{mark}", f"{room}.{role}.{'0' * 64}", f"x.{role}.{mark}", "a.b", ""):
        c = TestClient(app); c.cookies.set("etizan", bad); assert c.get("/api/me").status_code == 401


@pytest.mark.parametrize("role,decide,task", [("supervisor", 403, 404), ("executive", 403, 403), ("quality", 403, 403)])
def test_roles(app, role, decide, task):
    c = TestClient(app); c.post("/api/session", json={"role": role})
    assert c.get("/api/now").status_code == 200
    assert c.post("/api/decisions", json={"action": "divert", "verdict": "approved"}).status_code == decide
    assert c.post("/api/clock", json={"hours": 1}).status_code == 403
    assert c.post("/api/tasks/999/done", json={}).status_code == task


def test_cross_site_and_malformed_writes(user):
    assert user.post("/api/clock", json={"hours": 1}, headers={"origin": "https://evil.example"}).status_code == 415
    assert user.post("/api/clock", content="hours=1", headers={"content-type": "application/x-www-form-urlencoded"}).status_code == 415
    for body in ({"hours": 0}, {"hours": 99}, {"hours": 1, "t": 5}): assert user.post("/api/clock", json=body).status_code == 422
    assert user.post("/api/simulate", json={"surge_pct": 9999}).status_code == 422


def test_full_journey(user):
    """رحلة مدير المناوبة: تنبيه، ثم قرار، ثم مهمة، ثم مرور الوقت، ثم أثر."""
    a = user.get("/api/now").json()["alert"]
    assert a["breach_at"] == "20:00" and a["risk_pct"] > 50 and a["best"]["start_by"]
    o = best(user)
    v = user.post("/api/decisions", json={"action": o["key"], "verdict": "approved"}).json()
    assert v["active"]["action"] == o["key"] and len(v["tasks"]) == len(o["key"].split("+"))
    for k in v["tasks"]: assert user.post(f"/api/tasks/{k['id']}/done", json={}).status_code == 200
    n = user.post("/api/clock", json={"hours": 5}).json()
    assert n["time"].endswith("21:00") and n["alert"] is None and n["open_tasks"] == 0
    i = user.get("/api/impact").json()
    assert i["without"]["peak"] == 47 and i["with"]["peak"] < i["without"]["peak"] and i["with"]["patient_hours_over"] < i["without"]["patient_hours_over"]
    assert user.get("/api/report.csv").text.startswith("\ufeff")
    assert user.post("/api/reset", json={}).json()["time"].endswith("16:00") and user.get("/api/decisions").json()["history"] == []


def test_before_any_decision_both_paths_are_equal(user):
    i = user.post("/api/clock", json={"hours": 4}) and user.get("/api/impact").json()
    assert i["with"] == i["without"]


def test_rejection_needs_a_reason_and_changes_nothing(user):
    k = best(user)["key"]
    assert user.post("/api/decisions", json={"action": k, "verdict": "rejected"}).status_code == 422
    r = user.post("/api/decisions", json={"action": k, "verdict": "rejected", "reason": "الكادر غير متاح"}).json()
    assert r["active"] is None and r["tasks"] == [] and r["history"][0]["reason"] == "الكادر غير متاح"


def test_one_active_decision_even_when_clicked_together(user):
    keys = [o["key"] for o in user.get("/api/decisions").json()["options"] if o["feasible"]][:4]
    with ThreadPoolExecutor(4) as pool: codes = list(pool.map(lambda k: user.post("/api/decisions", json={"action": k, "verdict": "approved"}).status_code, keys))
    assert sorted(codes) == [200] + [409] * (len(keys) - 1)


def test_late_task_is_reminded_then_escalated(user):
    user.post("/api/decisions", json={"action": "divert", "verdict": "approved"})
    kinds = lambda: [x["kind"] for x in user.get("/api/decisions").json()["log"]]
    user.post("/api/clock", json={"hours": 1}); assert "remind" in kinds() and "escalate" not in kinds()
    user.post("/api/clock", json={"hours": 2}); assert kinds().count("escalate") == 1 and kinds().count("remind") == 1


def test_rooms_are_isolated(app, user):
    user.post("/api/clock", json={"hours": 2})
    other = TestClient(app); other.post("/api/session", json={"role": "manager"})
    assert other.get("/api/now").json()["time"].endswith("16:00")
    user.post("/api/session", json={"role": "executive"}); assert user.get("/api/now").json()["time"].endswith("18:00")      # تبديل الدور لا يعيد السيناريو


def test_crisis_and_views(user):
    s = user.post("/api/simulate", json={"surge_pct": 60}).json()
    assert s["without_action"]["success_pct"] <= s["calm"]["success_pct"]
    assert len(user.get("/api/flow").json()["departments"]) == 5
    f = user.get("/api/forecast/ward").json(); assert len(f["series"]) == 13 + 24 and len(f["honesty"]["rows"]) == 24
    assert user.get("/api/forecast/nope").status_code == 404 and user.get("/api/nope").status_code == 404


def test_malformed_input_is_refused_not_crashed(user):
    j = {"content-type": "application/json"}
    assert user.post("/api/tasks/99999999999999999999999/done", json={}).status_code == 422
    assert user.post("/api/simulate", content='{"surge_pct":NaN}', headers=j).status_code == 422
    assert user.post("/api/decisions", content='{"action":"divert","verdict":"rejected","reason":"\\ud800abc"}', headers=j).status_code == 422
    assert user.post("/api/clock", content=(b" " * 4096 for _ in range(4)), headers=j).status_code == 411
    assert user.get("/api/decisions").status_code == 200


def test_active_decision_reaches_simulator_and_assistant(user):
    user.post("/api/decisions", json={"action": best(user)["key"], "verdict": "approved"})
    with_it = user.post("/api/simulate", json={}).json()["calm"]["success_pct"]
    user.post("/api/reset", json={}); assert with_it > user.post("/api/simulate", json={}).json()["calm"]["success_pct"]
    user.post("/api/decisions", json={"action": "divert", "verdict": "approved"})
    keys = [o["key"] for o in user.post("/api/simulate", json={"surge_pct": 60}).json()["options"]]; assert keys and not any("divert" in k for k in keys)
    assert "قرار قائم" in user.post("/api/assistant", json={"question": "ما اقتراحك؟"}).json()["text"]


def test_assistant_endpoint_is_labelled_and_limited(user):
    r = user.post("/api/assistant", json={"question": "ما اقتراحك؟"}).json()
    assert r["source"] == "rules" and "Gemini" in r["note"]
    assert user.post("/api/assistant", json={"question": "س" * 601}).status_code == 422
    codes = [user.post("/api/assistant", json={"question": "؟"}).status_code for _ in range(30)]
    assert codes[-1] == 429 and codes[0] == 200


def test_csv_formula_is_neutralised(user):
    user.post("/api/decisions", json={"action": "ward", "verdict": "rejected", "reason": "=HYPERLINK(1)"})
    assert "'=HYPERLINK" in user.get("/api/report.csv").text


def test_password_when_configured(engine, monkeypatch):
    monkeypatch.setenv("ETIZAN_PASSWORD", "x1")
    c = TestClient(create_app(engine, Store(), Assistant(engine)))
    assert c.post("/api/session", json={"role": "manager"}).status_code == 401
    assert c.post("/api/session", json={"role": "manager", "password": "x1"}).status_code == 200
