from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class ProfileRead(BaseModel):
    id: UUID
    name: str
    phone: str | None
    is_host: bool
    is_driver: bool
    phone_verified: bool
    created_at: datetime
    updated_at: datetime


class ProfileUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    phone: str | None = Field(default=None, max_length=50)


class RoleToggleRequest(BaseModel):
    role: Literal["is_host", "is_driver"]
