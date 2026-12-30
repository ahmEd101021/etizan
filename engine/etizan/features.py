"""خصائص النموذج. كل خاصية إما ملحوظة حتى لحظة التوقع t، أو معلومة مسبقًا عن الساعة المستهدفة (تقويم وجدول)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import DEPARTMENTS, HOLIDAYS, KEYS, MAX_HORIZON, RAMADAN, in_ranges

NAMES = {
    "h": "بُعد الساعة المستهدفة", "dept": "القسم", "now": "الحمل الحالي", "d1": "تغير آخر ساعة", "d3": "تغير آخر 3 ساعات", "d6": "تغير آخر 6 ساعات",
    "mean24": "متوسط آخر 24 ساعة", "mean168": "متوسط آخر أسبوع", "day_ago": "الساعة نفسها أمس", "week_ago": "الساعة نفسها الأسبوع الماضي",
    "profile": "النمط المعتاد لهذه الساعة", "gap": "الفرق عن المعتاد الآن", "arr3": "الوصول في آخر 3 ساعات", "arr_gap": "الوصول مقارنة بالمعتاد", "boarding": "المنتظرون سريرًا",
    "ward_load": "حمل التنويم", "icu_load": "حمل العناية المركزة", "ed_load": "حمل الطوارئ", "staff_gap": "نقص الكادر الحالي", "rostered": "الكادر المجدول",
    "hour": "ساعة اليوم", "dow": "يوم الأسبوع", "weekend": "نهاية الأسبوع", "ramadan": "رمضان", "holiday": "إجازة رسمية", "season": "الموسم", "to_shift": "ساعات حتى تبديل المناوبة",
}
FEATURES = list(NAMES)


def wide(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    return {c: df.pivot(index="time", columns="dept", values=c)[KEYS] for c in df.columns if c not in ("time", "dept")}


class Panel:
    """يجهز الجداول مرة واحدة ثم يبني خصائص أي لحظات توقع وآفاق."""

    def __init__(self, df: pd.DataFrame):
        w = wide(df)
        self.index: pd.DatetimeIndex = w["demand"].index
        self.beds = np.array([DEPARTMENTS[k].beds for k in KEYS], float)
        self.demand = w["demand"].to_numpy(float)
        self.capacity = w["capacity"].to_numpy(float)
        self.load = self.demand / self.beds
        self.staff, self.rostered = w["staff"].to_numpy(float), w["rostered"].to_numpy(float)
        load, arr = pd.DataFrame(self.load), pd.DataFrame(w["arrivals"].to_numpy(float))
        self.mean24, self.mean168 = load.rolling(24).mean().to_numpy(), load.rolling(168).mean().to_numpy()
        self.arr3 = arr.rolling(3).sum().to_numpy()
        self.boarding = w["boarding"].to_numpy(float)
        # متوسط الساعة نفسها من الأسبوع في الأسابيع الأربعة السابقة، دون الساعة الحالية
        self.profile = np.mean([load.shift(168 * i).to_numpy() for i in (1, 2, 3, 4)], axis=0)
        self.arr_profile = np.mean([pd.DataFrame(self.arr3).shift(168 * i).to_numpy() for i in (1, 2, 3, 4)], axis=0)
        ix = self.index
        self.cal = np.column_stack([ix.hour, ix.day_of_week, np.isin(ix.day_of_week, (4, 5)), [in_ranges(d, RAMADAN) for d in ix.date],
                                    [in_ranges(d, HOLIDAYS) for d in ix.date], np.cos(2 * np.pi * (ix.day_of_year - 10) / 365.25)]).astype(float)

    first = 168 * 4  # أول لحظة تكتمل فيها الخصائص

    def build(self, origins: np.ndarray, horizons=range(1, MAX_HORIZON + 1)) -> tuple[np.ndarray, dict[str, np.ndarray]]:
        """يعيد المصفوفة ومعها t وh والقسم لكل صف. الهدف: الحمل نسبةً إلى الأسرّة."""
        hs, ds = np.asarray(list(horizons)), np.arange(len(KEYS))
        t, h, d = (a.ravel() for a in np.meshgrid(origins, hs, ds, indexing="ij"))
        g = t + h
        week = g - 168
        profile = self.profile[g, d]      # يستخدم قيمًا قبل g بأسبوع على الأقل، أي قبل t
        day = np.where(h <= 24, g - 24, t)
        cols = {
            "h": h, "dept": d, "now": self.load[t, d], "d1": self.load[t, d] - self.load[t - 1, d], "d3": self.load[t, d] - self.load[t - 3, d], "d6": self.load[t, d] - self.load[t - 6, d],
            "mean24": self.mean24[t, d], "mean168": self.mean168[t, d], "day_ago": self.load[day, d], "week_ago": self.load[week, d],
            "profile": profile, "gap": self.load[t, d] - self.profile[t, d], "arr3": self.arr3[t, d] / self.beds[d], "arr_gap": (self.arr3[t, d] - self.arr_profile[t, d]) / self.beds[d],
            "boarding": self.boarding[t, 0], "ward_load": self.load[t, 1], "icu_load": self.load[t, 2], "ed_load": self.load[t, 0],
            "staff_gap": self.rostered[t, d] - self.staff[t, d], "rostered": self.rostered[g, d],
            "hour": self.cal[g, 0], "dow": self.cal[g, 1], "weekend": self.cal[g, 2], "ramadan": self.cal[g, 3], "holiday": self.cal[g, 4], "season": self.cal[g, 5],
            "to_shift": (np.array([7, 15, 23, 31])[np.searchsorted([7, 15, 23], self.cal[t, 0], side="right")] - self.cal[t, 0]),
        }
        return np.column_stack([cols[c] for c in FEATURES]).astype(np.float32), {"t": t, "h": h, "d": d}

    def expected_capacity(self, t: np.ndarray, h: np.ndarray, d: np.ndarray) -> np.ndarray:
        """الطاقة المتوقعة: الكادر الحاضر حتى نهاية المناوبة، ثم المجدول ناقصًا متوسط الغياب الملحوظ في آخر أسبوع."""
        g = t + h
        now_h = self.cal[t, 0]
        left = np.array([7, 15, 23, 31])[np.searchsorted([7, 15, 23], now_h, side="right")] - now_h
        cs = np.vstack([np.zeros(len(KEYS)), np.cumsum(self.staff, 0)]), np.vstack([np.zeros(len(KEYS)), np.cumsum(self.rostered, 0)])
        seen = [(c[t + 1, d] - c[t - 167, d]) for c in cs]
        rate = np.divide(seen[0], seen[1], out=np.ones_like(seen[0]), where=seen[1] > 0)
        staff = np.where(h < left, self.staff[t, d], np.round(self.rostered[g, d] * rate))
        per = np.array([DEPARTMENTS[k].per_nurse for k in KEYS])
        return np.minimum(self.beds[d], np.floor(per[d] * staff))

    def baseline(self, t: np.ndarray, h: np.ndarray, d: np.ndarray) -> np.ndarray:
        return self.load[t + h - 168, d]
