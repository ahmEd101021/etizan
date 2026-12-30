import numpy as np
import pytest

from etizan.config import HOURS, KEYS
from etizan.features import Panel
from etizan.generator import generate


@pytest.fixture(scope="session")
def data():
    return generate(seed=11)


def test_shape_and_reproducible(data):
    df, _ = data
    assert len(df) == HOURS * len(KEYS) == 65_760
    assert not df.isna().any().any() and (df[["demand", "capacity", "boarding"]] >= 0).all().all()
    assert generate(seed=11)[0].equals(df)


def test_patients_are_conserved(data):
    """التغير في عدد المرضى يساوي الداخلين ناقص الخارجين."""
    ed = data[0].query("dept == 'ed'")
    assert (ed.demand.diff().iloc[1:] == (ed.arrivals - ed.departures).iloc[1:]).all()


def test_shocks_are_not_a_column(data):
    assert not {"surge", "outage", "shock", "kind"} & set(data[0].columns)


def test_no_leakage_from_the_future(data):
    """نفسد كل ما بعد لحظة التوقع. يجب ألا تتغير أي خاصية ولا الطاقة المتوقعة."""
    df = data[0]
    t = 6000
    a = Panel(df)
    broken = df.copy()
    future = broken.time > a.index[t]
    rng = np.random.default_rng(0)
    for c in ("demand", "arrivals", "departures", "boarding", "staff", "capacity"):
        broken.loc[future, c] = rng.integers(0, 500, future.sum())
    b = Panel(broken)
    xa, m = a.build(np.array([t])); xb, _ = b.build(np.array([t]))
    assert np.array_equal(xa, xb)
    assert np.array_equal(a.expected_capacity(**m), b.expected_capacity(**m))
