from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field, model_validator


class BookingCreate(BaseModel):
    charger_id: UUID
    vehicle_id: UUID
    start_time: datetime
    end_time: datetime

    @model_validator(mode="after")
    def validate_window(self) -> "BookingCreate":
        for value in (self.start_time, self.end_time):
            if value.tzinfo is None or value.utcoffset() is None:
                raise ValueError("start_time and end_time must be timezone-aware")
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be after start_time")
        return self


class BookingRead(BaseModel):
    id: UUID
    driver_id: UUID
    charger_id: UUID
    vehicle_id: UUID
    start_time: datetime
    end_time: datetime
    status: str
    estimated_cost: Decimal
    cancellation_fee: Decimal
    simulated: bool = True
    simulated_estimated_cost: Decimal
    simulated_cancellation_fee: Decimal
    created_at: datetime
    updated_at: datetime

    @model_validator(mode="before")
    @classmethod
    def add_simulation_labels(cls, value):
        if isinstance(value, dict):
            value = dict(value)
            value.setdefault("simulated", True)
            value.setdefault("simulated_estimated_cost", value.get("estimated_cost"))
            value.setdefault("simulated_cancellation_fee", value.get("cancellation_fee"))
        return value
