from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_CEILING, ROUND_HALF_UP


@dataclass(frozen=True)
class PricingConfig:
    billing_increment_minutes: int = 15
    platform_fee_rate: Decimal = Decimal("0.10")
    cancellation_window: timedelta = timedelta(hours=2)
    late_cancellation_rate: Decimal = Decimal("0.50")


PRICING_CONFIG = PricingConfig()
_CENT = Decimal("0.01")


@dataclass(frozen=True)
class PricingBreakdown:
    duration_minutes: Decimal
    billable_minutes: int
    base_cost: Decimal
    platform_fee: Decimal
    total_estimate: Decimal


class InvalidDurationError(ValueError):
    pass


class CancellationNotAllowedError(ValueError):
    pass


def calculate_estimate(
    price_per_hour: Decimal | int | float | str,
    start_time: datetime,
    end_time: datetime,
    config: PricingConfig = PRICING_CONFIG,
) -> PricingBreakdown:
    duration = end_time - start_time
    duration_minutes = Decimal(str(duration.total_seconds())) / Decimal("60")
    if duration_minutes <= 0:
        raise InvalidDurationError("Booking duration must be positive")

    increment = Decimal(config.billing_increment_minutes)
    billable_minutes = int(
        (duration_minutes / increment).to_integral_value(rounding=ROUND_CEILING)
        * increment
    )
    hourly_rate = Decimal(str(price_per_hour))
    base_cost = (hourly_rate * Decimal(billable_minutes) / Decimal("60")).quantize(
        _CENT, rounding=ROUND_HALF_UP
    )
    platform_fee = (base_cost * config.platform_fee_rate).quantize(
        _CENT, rounding=ROUND_HALF_UP
    )
    return PricingBreakdown(
        duration_minutes=duration_minutes,
        billable_minutes=billable_minutes,
        base_cost=base_cost,
        platform_fee=platform_fee,
        total_estimate=base_cost + platform_fee,
    )


def cancellation_fee(
    total_estimate: Decimal | int | float | str,
    start_time: datetime,
    cancelled_at: datetime,
    config: PricingConfig = PRICING_CONFIG,
) -> Decimal:
    if cancelled_at >= start_time:
        raise CancellationNotAllowedError("Cancellation is not allowed after the booking starts")
    if start_time - cancelled_at >= config.cancellation_window:
        return Decimal("0.00")
    return (Decimal(str(total_estimate)) * config.late_cancellation_rate).quantize(
        _CENT, rounding=ROUND_HALF_UP
    )


def host_share(
    total_estimate: Decimal | int | float | str,
    config: PricingConfig = PRICING_CONFIG,
) -> Decimal:
    """Return the simulated host share before the configured platform fee."""
    return (
        Decimal(str(total_estimate))
        / (Decimal("1") + config.platform_fee_rate)
    ).quantize(_CENT, rounding=ROUND_HALF_UP)
