from decimal import Decimal

from pydantic import BaseModel


class HostEarningsRead(BaseModel):
    simulated: bool
    simulated_earnings: Decimal
    eligible_booking_count: int
    currency: str
    note: str
