from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, model_validator

ConnectorType = Literal["type1", "type2", "ccs2", "chademo"]


class ChargerCreate(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    description: str | None = None
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    private_address: str = Field(min_length=1, max_length=300)
    connector_type: ConnectorType
    power_kw: float = Field(gt=0)
    price_per_hour: float = Field(ge=0)
    access_instructions: str | None = None


class ChargerUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = None
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    private_address: str | None = Field(default=None, min_length=1, max_length=300)
    connector_type: ConnectorType | None = None
    power_kw: float | None = Field(default=None, gt=0)
    price_per_hour: float | None = Field(default=None, ge=0)
    access_instructions: str | None = None

    @model_validator(mode="after")
    def reject_null_required_fields(self) -> "ChargerUpdate":
        required_when_supplied = {
            "title",
            "latitude",
            "longitude",
            "private_address",
            "connector_type",
            "power_kw",
            "price_per_hour",
        }
        for field_name in required_when_supplied & self.model_fields_set:
            if getattr(self, field_name) is None:
                raise ValueError(f"{field_name} cannot be null")
        return self


class ChargerOwnerRead(BaseModel):
    id: UUID
    host_id: UUID
    title: str
    description: str | None
    public_latitude: float
    public_longitude: float
    private_address: str
    exact_latitude: float
    exact_longitude: float
    connector_type: ConnectorType
    power_kw: float
    price_per_hour: float
    currency: str
    status: Literal["active", "inactive"]
    verification_status: Literal["self_reported", "under_review", "verified"]
    access_instructions: str | None
    created_at: datetime
    updated_at: datetime


class ChargerPublicRead(BaseModel):
    id: UUID
    public_latitude: float
    public_longitude: float
    title: str
    description: str | None
    connector_type: ConnectorType
    power_kw: float
    price_per_hour: float
    currency: str
    verification_status: Literal["self_reported", "under_review", "verified"]
    status: Literal["active", "inactive"]
