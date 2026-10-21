from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel


class SessionRead(BaseModel):
    id: UUID
    booking_id: UUID
    session_status: str
    started_at: datetime
    ended_at: datetime | None
    simulated_energy_kwh: Decimal | None
    simulated_cost: Decimal
    simulated: bool
    created_at: datetime
