"""Unit tests for capacity, minimum-menu and interval rules."""
from datetime import datetime, timedelta, timezone

import pytest

from app.business_logic.booking_errors import DomainError
from app.business_logic.booking_rules import minimum_menu_quantity, normalize_booking_window, overlaps


@pytest.mark.parametrize("capacity,expected", [(2, 1), (4, 2), (6, 3), (3, 2), (5, 3), (8, 4)])
def test_minimum_menu_is_ceil_half_of_capacity(capacity, expected):
    assert minimum_menu_quantity(capacity) == expected


def test_overlapping_period_uses_half_open_interval_rule():
    start = datetime(2027, 1, 1, 10, tzinfo=timezone.utc)
    end = start + timedelta(hours=2)
    assert overlaps(start, end, end - timedelta(minutes=10), end + timedelta(hours=1))
    assert not overlaps(start, end, end, end + timedelta(hours=1))
    assert not overlaps(start, end, start - timedelta(hours=1), start)


def test_booking_window_requires_timezone_and_positive_duration():
    start = datetime(2027, 1, 1, 10, tzinfo=timezone.utc)
    assert normalize_booking_window(start, start + timedelta(hours=1)) == (start, start + timedelta(hours=1))
    with pytest.raises(DomainError) as no_zone:
        normalize_booking_window(datetime(2027, 1, 1, 10), start + timedelta(hours=1))
    assert no_zone.value.code == "TIMEZONE_REQUIRED"
    with pytest.raises(DomainError) as invalid_range:
        normalize_booking_window(start, start)
    assert invalid_range.value.code == "INVALID_TIME_RANGE"
