from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, model_validator


class SlotCreate(BaseModel):
    start_time: datetime
    end_time: datetime

    @model_validator(mode="after")
    def validate_window(self) -> "SlotCreate":
        for value in (self.start_time, self.end_time):
            if value.tzinfo is None or value.utcoffset() is None:
                raise ValueError("start_time and end_time must be timezone-aware")
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be after start_time")
        return self


class SlotRead(BaseModel):
    id: UUID
    charger_id: UUID
    start_time: datetime
    end_time: datetime
    created_at: datetime


class AvailabilitySlotRead(BaseModel):
    start_time: datetime
    end_time: datetime


class AvailabilityResponse(BaseModel):
    charger_id: UUID
    slots: list[AvailabilitySlotRead]
