import json
from types import SimpleNamespace

import numpy as np
import pytest

from etizan import alerts, assistant as A
from etizan.engine import Engine
from etizan.forecast import exceed_probability, widen
from etizan.generator import generate
from etizan.simulate import ACTIONS, Scenario, run, with_action

WHEN = "2026-11-15 14:00"


@pytest.fixture(scope="session")
def t(engine): return engine.index(WHEN)


def test_alert_scoring():
    over = np.zeros(60, bool); over[[20, 21, 22, 40]] = True          # ساعة 40 وحدها لا تُعد
    p = np.zeros(60); p[15:20] = .9; p[50] = .9
    r = alerts.merge([alerts.score(p, over, .5)])
    assert (r["events"], r["caught"], r["alerts"], r["true_alerts"], r["median_lead"]) == (1, 1, 2, 1, 5)


def test_lead_never_exceeds_window():
    over = np.zeros(60, bool); over[40:43] = True
    assert alerts.score(np.where(np.arange(60) < 40, 1.0, 0), over, .5)["leads"] == [alerts.WINDOW]


def test_probability_is_monotonic():
    q = np.tile([.4, .6, .8], (5, 1))
    p = exceed_probability(q, np.array([.1, .4, .6, .8, 2]))
    assert np.allclose(p, [1, .9, .5, .1, 0])


def test_calibration_ignores_future_errors():
    """خطأ ساعة لم تأت بعد لا يغيّر نطاق اليوم."""
    n = 400
    t, h, d = np.arange(n), np.ones(n, int), np.zeros(n, int)
    raw = np.tile([.4, .5, .6], (n, 1)); y = np.full(n, .5); today = np.where(t >= 300, 300, -1)
    y2 = y.copy(); y2[300:] = 9
    assert np.array_equal(widen(raw, y, t, h, d, today)[300:], widen(raw, y2, t, h, d, today)[300:])


def test_forecast_uses_only_the_past(engine, t):
    """المسار الحي: نفسد المستقبل كله ونتأكد أن التوقع والمحاكاة والاقتراحات لا تتغير."""
    df = generate()[0]
    later = df.time > engine.panel.index[t]
    for c in ("demand", "arrivals", "departures", "boarding", "staff", "capacity"):
        df.loc[later, c] = np.random.default_rng(1).integers(0, 300, later.sum())
    other = Engine(df)
    assert np.allclose(engine.forecast(t)["q"], other.forecast(t)["q"])
    assert engine.options(t, runs=20) == other.options(t, runs=20)


def test_simulation_is_reproducible_and_actions_never_hurt(engine, t):
    s, off = engine._base(t)
    base = run(s, engine.flow, runs=60, offset=off)
    assert np.array_equal(base.paths, run(s, engine.flow, runs=60, offset=off).paths)
    for a in ACTIONS:
        assert run(s, engine.flow, with_action(Scenario(), a), runs=60, offset=off).success >= base.success - .05


@pytest.mark.parametrize("crisis", [Scenario(surge=1.8), Scenario(absence=.4), Scenario(closed_beds=40), Scenario(imaging_down=True)])
def test_crises_never_help(engine, t, crisis):
    s, off = engine._base(t)
    assert run(s, engine.flow, crisis, runs=60, offset=off).success <= run(s, engine.flow, runs=60, offset=off).success + .05


def test_baseline_matches_forecast(engine, t):
    f = engine.forecast(t)["q"][:8, 0, 1]
    assert np.allclose(engine.options(t)["without_action"]["path"], f, atol=1)


def test_index_rejects_training_period(engine):
    with pytest.raises(ValueError): engine.index("2025-09-01 10:00")


# المساعد: عميل وهمي ينفذ ما يفعله Gemini، دون شبكة
class Fake:
    def __init__(self, act): self.act, self.chats = act, self
    def create(self, model, config): self.config = config; return self
    def send_message(self, question): return SimpleNamespace(text=self.act({f.__name__: f for f in self.config.tools}))


def test_assistant_answers_from_tools(engine, t):
    def act(tools):
        o = tools["compare_actions"]()
        return f"أقترح {o['options'][0]['name']}، ويرفع الاحتمال إلى {o['options'][0]['success_pct']}%."
    a = A.Assistant(engine, Fake(act)).ask(t)
    assert (a.source, a.tools, a.unverified) == ("gemini", ["compare_actions"], [])


def test_invented_number_is_flagged(engine, t):
    a = A.Assistant(engine, Fake(lambda tools: (tools["compare_actions"](), "سينجح بنسبة ٩٩٫٧٣%")[1])).ask(t)
    assert a.unverified == ["99.73"]


def test_numbers_without_data_are_rejected(engine, t):
    assert A.Assistant(engine, Fake(lambda tools: "النجاح 90%")).ask(t).source == "rules"
    assert A.Assistant(engine, Fake(lambda tools: "أعتذر، هذا سؤال للفريق الطبي.")).ask(t).source == "gemini"


def test_outage_falls_back_and_says_so(engine, t):
    def act(tools): raise TimeoutError
    a = A.Assistant(engine, Fake(act)).ask(t)
    assert a.source == "rules" and "Gemini" in a.note and a.text


def test_no_key_falls_back(engine, t, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    assert A.Assistant(engine).ask(t).source == "rules"


def test_assistant_has_no_tool_that_acts(engine, t):
    assert {f.__name__ for f in A.Assistant(engine, Fake(None))._tools(t, [])} == {"hospital_status", "compare_actions", "try_crisis"}


def test_crisis_inputs_are_clamped(engine, t):
    r = {f.__name__: f for f in A.Assistant(engine, Fake(None))._tools(t, [])}["try_crisis"](patient_surge_pct=9999, closed_ward_beds=-5)
    assert r["crisis"]["patient_surge_pct"] == 150 and r["crisis"]["closed_ward_beds"] == 0
    json.dumps(r)


def test_workers_do_not_change_results(engine):
    from concurrent.futures import ProcessPoolExecutor
    from multiprocessing import get_context
    from etizan.simulate import run_many
    s, off = engine._base(engine.index("2026-11-08 16:00")); plans = [Scenario(), with_action(Scenario(), ACTIONS[0])]
    with ProcessPoolExecutor(2, mp_context=get_context("spawn")) as pool: many = run_many(s, engine.flow, plans, 41, offset=off, pool=pool)
    for a, b in zip(many, run_many(s, engine.flow, plans, 41, offset=off)): assert np.array_equal(a.paths, b.paths)


def test_same_question_is_computed_once():
    import threading, time
    from etizan.shared import shared
    calls = []
    @shared(4)
    def slow(x, y=()): calls.append(x); time.sleep(.05); return x * 2
    got = []; ts = [threading.Thread(target=lambda i=i: got.append(slow(3) if i % 2 else slow(3, y=()))) for i in range(8)]
    [t.start() for t in ts]; [t.join() for t in ts]
    assert got == [6] * 8 and calls == [3]
