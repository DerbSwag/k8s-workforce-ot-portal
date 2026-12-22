"""Sanitized Workforce Attendance & Executive OT Cost Engine.

Implements:
1. 15-minute punch deduplication.
2. 30-minute floor rounding with 12-hour daily cap.
3. Regular (1.5x) and Holiday (3.0x) financial OT cost calculation.
4. Timezone-safe 26-25 payroll cycle boundary calculation (Asia/Bangkok).
5. Chained SHA-256 revision hashing for immutable audit trails.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Iterable, List, Tuple
from zoneinfo import ZoneInfo

BANGKOK_TZ = ZoneInfo("Asia/Bangkok")
DEDUP_MINUTES = 15
MAX_OT_HOURS_CAP = 12.0


@dataclass(frozen=True)
class PayrollPeriod:
    start: date
    end: date


def deduplicate_punches(
    punches: Iterable[datetime], window_minutes: int = DEDUP_MINUTES
) -> List[datetime]:
    """Collapse biometric bounce punches occurring within `window_minutes`."""
    ordered = sorted(punches)
    if not ordered:
        return []

    kept: List[datetime] = [ordered[0]]
    threshold = timedelta(minutes=window_minutes)
    for punch in ordered[1:]:
        if punch - kept[-1] >= threshold:
            kept.append(punch)
    return kept


def floor_ot_hours(ot_minutes: int, cap_hours: float = MAX_OT_HOURS_CAP) -> float:
    """Floor OT minutes to 30-minute increments, capped at `cap_hours`."""
    if ot_minutes <= 0:
        return 0.0
    hours = (ot_minutes // 30) * 0.5
    return min(hours, cap_hours)


def calculate_ot_cost(
    ot_minutes: int, daily_wage: float, is_holiday: bool = False
) -> float:
    """Convert raw OT minutes into financial cost (1.5x regular, 3.0x holiday)."""
    hours = floor_ot_hours(ot_minutes)
    hourly_rate = daily_wage / 8.0
    multiplier = 3.0 if is_holiday else 1.5
    return round(hours * hourly_rate * multiplier, 2)


def get_payroll_period(reference_date: date | None = None) -> PayrollPeriod:
    """Return the 26-25 payroll period for a local calendar date in Asia/Bangkok.

    - Days 1..25 of month M  -> 26/(M-1) .. 25/M
    - Days 26..end of month M -> 26/M     .. 25/(M+1)
    """
    today = reference_date or datetime.now(BANGKOK_TZ).date()
    if today.day >= 26:
        start = today.replace(day=26)
        if today.month == 12:
            end = date(today.year + 1, 1, 25)
        else:
            end = date(today.year, today.month + 1, 25)
    else:
        end = today.replace(day=25)
        if today.month == 1:
            start = date(today.year - 1, 12, 26)
        else:
            start = date(today.year, today.month - 1, 26)
    return PayrollPeriod(start=start, end=end)


def compute_revision_hash(payload: dict, prev_hash: str = "GENESIS") -> str:
    """Compute chained SHA-256 signature for an attendance/OT approval revision."""
    canonical = json.dumps(
        {"prev_hash": prev_hash, "payload": payload},
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def split_period_dates(period: PayrollPeriod) -> Tuple[str, str]:
    """Return ISO calendar strings without UTC conversion drift."""
    return period.start.isoformat(), period.end.isoformat()
