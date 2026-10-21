from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.chargers import ConnectorType


class VehicleCreate(BaseModel):
    vehicle_model: str = Field(min_length=1, max_length=100)
    connector_type: ConnectorType


class VehicleRead(BaseModel):
    id: UUID
    user_id: UUID
    vehicle_model: str
    connector_type: ConnectorType
    created_at: datetime
