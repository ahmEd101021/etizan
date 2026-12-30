"""إعدادات المستشفى التجريبي. ما هنا معلوم لإدارة أي مستشفى: الأقسام والطاقة ونسب التمريض والتقويم.
أما معاملات توليد البيانات فمعزولة في generator.py، ولا يستوردها التنبؤ ولا المحاكي."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class Department:
    key: str
    name: str
    beds: int          # الأسرّة، أو المواعيد المتزامنة، أو الفحوص في الساعة
    per_nurse: float   # ما يغطيه الممرض الواحد (أو الجهاز في الأشعة)
    roster: tuple[int, int, int]  # المجدولون في مناوبات 7 و15 و23


DEPARTMENTS = {d.key: d for d in (
    Department("ed", "الطوارئ", 40, 4, (11, 11, 10)),
    Department("ward", "التنويم", 120, 6, (21, 21, 20)),
    Department("icu", "العناية المركزة", 20, 1.5, (14, 14, 14)),
    Department("clinics", "العيادات", 60, 6, (11, 11, 0)),
    Department("radiology", "الأشعة", 24, 8, (3, 3, 3)),
)}
KEYS = list(DEPARTMENTS)

START, HOURS = "2025-06-01", 548 * 24
TRAIN_END, CALIB_END = "2026-06-01", "2026-09-01"   # 12 شهرًا تدريب، 3 ضبط، 3 اختبار
MAX_HORIZON = 24

RAMADAN = [(date(2026, 2, 18), date(2026, 3, 19))]
HOLIDAYS = [(date(2025, 6, 5), date(2025, 6, 10)), (date(2025, 9, 23), date(2025, 9, 23)), (date(2026, 2, 22), date(2026, 2, 22)),
            (date(2026, 3, 20), date(2026, 3, 24)), (date(2026, 5, 26), date(2026, 5, 31)), (date(2026, 9, 23), date(2026, 9, 23))]


def in_ranges(day: date, ranges: list[tuple[date, date]]) -> bool:
    return any(a <= day <= b for a, b in ranges)


def shift_of(hour: int) -> int:
    return 0 if 7 <= hour < 15 else 1 if 15 <= hour < 23 else 2


def effective_capacity(dept: Department, staff: float) -> float:
    """الطاقة الفعلية هي الأقل بين الأسرّة وما يغطيه الكادر الحاضر."""
    return float(min(dept.beds, int(dept.per_nurse * staff)))
