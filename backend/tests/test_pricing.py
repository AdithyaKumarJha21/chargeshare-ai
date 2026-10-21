from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from app.pricing import (
    CancellationNotAllowedError,
    InvalidDurationError,
    calculate_estimate,
    cancellation_fee,
    host_share,
)


START = datetime(2026, 1, 1, 12, tzinfo=timezone.utc)


def test_estimate_rounds_up_to_next_fifteen_minutes():
    result = calculate_estimate(Decimal("200"), START, START + timedelta(minutes=70))

    assert result.duration_minutes == Decimal("70")
    assert result.billable_minutes == 75
    assert result.base_cost == Decimal("250.00")
    assert result.platform_fee == Decimal("25.00")
    assert result.total_estimate == Decimal("275.00")


def test_cancellation_at_least_two_hours_before_start_is_free():
    assert cancellation_fee(Decimal("275.00"), START, START - timedelta(hours=2)) == Decimal("0.00")


def test_cancellation_less_than_two_hours_before_start_is_half():
    assert cancellation_fee(Decimal("275.00"), START, START - timedelta(hours=1, minutes=59)) == Decimal("137.50")


def test_cancellation_at_start_is_rejected():
    with pytest.raises(CancellationNotAllowedError):
        cancellation_fee(Decimal("275.00"), START, START)


@pytest.mark.parametrize("minutes", [0, -1])
def test_non_positive_duration_is_rejected(minutes):
    with pytest.raises(InvalidDurationError):
        calculate_estimate(200, START, START + timedelta(minutes=minutes))


def test_host_share_reconciles_with_platform_fee():
    total = Decimal("250.00")
    share = host_share(total)
    platform_fee = (share * Decimal("0.10")).quantize(Decimal("0.01"))

    assert share == Decimal("227.27")
    assert abs(share + platform_fee - total) <= Decimal("0.01")
