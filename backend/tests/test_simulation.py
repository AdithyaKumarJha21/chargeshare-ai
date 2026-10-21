from decimal import Decimal

import pytest

from app.simulation import InvalidSessionDurationError, simulated_energy_kwh


@pytest.mark.parametrize(
    ("power_kw", "duration_hours", "expected"),
    [
        (7.2, 1, Decimal("7.200")),
        (7.2, 1.5, Decimal("10.800")),
        (3, Decimal("1") / Decimal("3"), Decimal("1.000")),
    ],
)
def test_simulated_energy(power_kw, duration_hours, expected):
    assert simulated_energy_kwh(power_kw, duration_hours) == expected


def test_zero_duration_is_rejected():
    with pytest.raises(InvalidSessionDurationError):
        simulated_energy_kwh(7.2, 0)
