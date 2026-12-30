"""التنبؤ: ثلاثة نماذج LightGBM للكميات 10% و50% و90%، مع معايرة متجددة تضبط صدق النطاق."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import lightgbm as lgb
import numpy as np

from .config import KEYS
from .features import FEATURES, Panel

QUANTILES = (0.1, 0.5, 0.9)
BUCKETS = np.array([1, 4, 9, 17])         # آفاق المعايرة: 1–3، 4–8، 9–16، 17–24
CALIB_DAYS = 56
PARAMS = dict(objective="quantile", learning_rate=0.06, num_leaves=63, min_data_in_leaf=200, feature_fraction=0.8, bagging_fraction=0.8, bagging_freq=1, verbosity=-1, seed=7, deterministic=True, force_row_wise=True)


@dataclass
class Forecaster:
    models: list[lgb.Booster] = field(default_factory=list)

    @classmethod
    def train(cls, panel: Panel, origins: np.ndarray, rounds: int = 350, seed: int = 7) -> "Forecaster":
        rng = np.random.default_rng(seed)
        pick = np.sort(rng.choice(origins, size=min(len(origins), 3600), replace=False))
        x, m = panel.build(pick)
        y = panel.load[m["t"] + m["h"], m["d"]]
        data = lgb.Dataset(x, y, feature_name=FEATURES, categorical_feature=["dept", "dow"], free_raw_data=False)
        return cls([lgb.train(PARAMS | {"alpha": q}, data, rounds) for q in QUANTILES])

    def raw(self, x: np.ndarray) -> np.ndarray:
        return np.sort(np.maximum(0, np.column_stack([m.predict(x) for m in self.models])), axis=1)

    def explain(self, x: np.ndarray) -> np.ndarray:
        """قيم SHAP الدقيقة للأشجار (TreeSHAP) للنموذج الأوسط، بلا عمود الأساس."""
        return self.models[1].predict(x, pred_contrib=True)[:, :-1]

    def save(self, folder: Path) -> None:
        folder.mkdir(parents=True, exist_ok=True)
        for q, m in zip(QUANTILES, self.models): (folder / f"q{int(q * 100)}.txt").write_bytes(m.model_to_string().encode())  # لا نمرر المسار إلى LightGBM: يفشل على ويندوز مع مجلد عربي

    @classmethod
    def load(cls, folder: Path) -> "Forecaster":
        return cls([lgb.Booster(model_str=(folder / f"q{int(q * 100)}.txt").read_bytes().decode()) for q in QUANTILES])


def cell(h: np.ndarray, d: np.ndarray) -> np.ndarray:
    return (np.searchsorted(BUCKETS, h, side="right") - 1) * len(KEYS) + d


def adjustment(raw: np.ndarray, y: np.ndarray, t: np.ndarray, h: np.ndarray, d: np.ndarray, start: int, coverage: float = 0.8) -> np.ndarray:
    """مقدار توسيع أو تضييق النطاق (CQR) لكل قسم وأفق، من أخطاء آخر 8 أسابيع انتهت ساعتها المستهدفة قبل start."""
    seen = (t + h < start) & (t >= start - CALIB_DAYS * 24)
    score, c = np.maximum(raw[seen, 0] - y[seen], y[seen] - raw[seen, 2]), cell(h[seen], d[seen])
    out = np.zeros(len(BUCKETS) * len(KEYS))
    for k in np.unique(c):
        s = score[c == k]
        if len(s) > 50: out[k] = np.quantile(s, min(1, coverage * (1 + 1 / len(s))))
    return out


def apply(raw: np.ndarray, adj: np.ndarray) -> np.ndarray:
    return np.column_stack([np.clip(raw[:, 0] - adj, 0, raw[:, 1]), raw[:, 1], np.maximum(raw[:, 2] + adj, raw[:, 1])])


def widen(raw: np.ndarray, y: np.ndarray, t: np.ndarray, h: np.ndarray, d: np.ndarray, today: np.ndarray) -> np.ndarray:
    """يطبق الضبط على كل توقع بحسب بداية أسبوعه."""
    c, adj = cell(h, d), np.zeros(len(t))
    for start in np.unique(today):
        now = today == start
        adj[now] = adjustment(raw, y, t, h, d, start)[c[now]]
    return apply(raw, adj)


def exceed_probability(q: np.ndarray, capacity: np.ndarray) -> np.ndarray:
    """احتمال تجاوز الطاقة باستيفاء خطي بين الكميات، مع ذيلين بطول النطاق نفسه."""
    lo, mid, hi = q.T
    pts = np.stack([lo - (mid - lo) * .8, lo, mid, hi, hi + (hi - mid) * .8])
    cdf = np.array([0, .1, .5, .9, 1])
    p = np.zeros(len(lo))
    for i in range(4):
        a, b = pts[i], pts[i + 1]
        inside = (capacity >= a) & (capacity < b)
        p[inside] = (cdf[i] + (cdf[i + 1] - cdf[i]) * (capacity - a)[inside] / np.maximum(b - a, 1e-9)[inside])
    p[capacity >= pts[4]] = 1
    return 1 - p
