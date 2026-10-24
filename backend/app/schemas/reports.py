from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field, model_validator


class ReportCreate(BaseModel):
    booking_id: UUID | None = None
    charger_id: UUID | None = None
    reason: str = Field(min_length=1, max_length=500)

    @model_validator(mode="after")
    def validate_subject(self) -> "ReportCreate":
        if (self.booking_id is None) == (self.charger_id is None):
            raise ValueError("Exactly one subject is required")
        return self


class ReportRead(BaseModel):
    id: UUID
    reporter_id: UUID
    charger_id: UUID | None
    booking_id: UUID | None
    reason: str
    status: str
    created_at: datetime
