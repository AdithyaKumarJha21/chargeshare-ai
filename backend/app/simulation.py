from decimal import Decimal, ROUND_HALF_UP


class InvalidSessionDurationError(ValueError):
    pass


def simulated_energy_kwh(power_kw, duration_hours) -> Decimal:
    duration = Decimal(str(duration_hours))
    if duration <= 0:
        raise InvalidSessionDurationError("Session duration must be positive")
    energy = Decimal(str(power_kw)) * duration
    return energy.quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)
