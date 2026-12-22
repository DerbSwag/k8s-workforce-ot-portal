from datetime import date, datetime

from demo.ot_engine import (
    calculate_ot_cost,
    compute_revision_hash,
    deduplicate_punches,
    floor_ot_hours,
    get_payroll_period,
)


def test_deduplicate_punches_collapses_15m_bounces():
    punches = [
        datetime(2026, 12, 15, 7, 0),
        datetime(2026, 12, 15, 7, 4),
        datetime(2026, 12, 15, 7, 15),
        datetime(2026, 12, 15, 19, 30),
    ]
    result = deduplicate_punches(punches)
    assert result == [
        datetime(2026, 12, 15, 7, 0),
        datetime(2026, 12, 15, 7, 15),
        datetime(2026, 12, 15, 19, 30),
    ]


def test_floor_ot_hours_and_cost_multipliers():
    assert floor_ot_hours(59) == 0.5
    assert floor_ot_hours(90) == 1.5
    assert floor_ot_hours(900) == 12.0

    # Daily wage 400 -> 50/hr; 90 mins (1.5h) * 50 * 1.5 = 112.50
    assert calculate_ot_cost(90, daily_wage=400.0, is_holiday=False) == 112.50
    # Holiday 3.0x -> 1.5h * 50 * 3.0 = 225.00
    assert calculate_ot_cost(90, daily_wage=400.0, is_holiday=True) == 225.00


def test_payroll_period_26_to_25_boundaries():
    assert get_payroll_period(date(2026, 12, 15)) == get_payroll_period(date(2026, 12, 25))
    p1 = get_payroll_period(date(2026, 12, 15))
    assert (p1.start, p1.end) == (date(2026, 11, 26), date(2026, 12, 25))

    p2 = get_payroll_period(date(2026, 12, 26))
    assert (p2.start, p2.end) == (date(2026, 12, 26), date(2027, 1, 25))

    p3 = get_payroll_period(date(2027, 1, 1))
    assert (p3.start, p3.end) == (date(2026, 12, 26), date(2027, 1, 25))

    # February & leap-year check
    p_leap = get_payroll_period(date(2028, 2, 29))
    assert (p_leap.start, p_leap.end) == (date(2028, 2, 26), date(2028, 3, 25))


def test_revision_hash_chain_is_deterministic():
    h1 = compute_revision_hash({"emp": "EMP-001", "ot_hours": 2.0})
    h2 = compute_revision_hash({"emp": "EMP-001", "ot_hours": 2.0})
    h3 = compute_revision_hash({"emp": "EMP-001", "ot_hours": 2.5}, prev_hash=h1)
    assert h1 == h2
    assert len(h1) == 64
    assert h3 != h1
