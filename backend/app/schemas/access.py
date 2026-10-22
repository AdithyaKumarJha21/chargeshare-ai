from uuid import UUID

from pydantic import BaseModel


class BookingAccessRead(BaseModel):
    booking_id: UUID
    status: str
    private_address: str
    exact_latitude: float
    exact_longitude: float
    access_instructions: str | None
    simulated: bool = False
