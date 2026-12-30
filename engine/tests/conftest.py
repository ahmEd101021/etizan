import pytest

from etizan.engine import ARTIFACTS, Engine


@pytest.fixture(scope="session")
def engine():
    if not (ARTIFACTS / "metrics.json").exists() or not (ARTIFACTS / "model").exists(): pytest.skip("شغّل python -m etizan.evaluate أولًا")
    return Engine()
