from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, model_validator

ConnectorType = Literal["type1", "type2", "ccs2", "chademo"]


class CandidateCharger(BaseModel):
    id: str
    title: str
    description: str | None = None
    public_latitude: float = Field(ge=-90, le=90)
    public_longitude: float = Field(ge=-180, le=180)
    connector_type: ConnectorType
    power_kw: float = Field(gt=0)
    price_per_hour: float = Field(ge=0)
    currency: str = "INR"
    verification_status: str = "self_reported"
    status: Literal["active", "inactive"] = "active"
    available_slot_covers_window: bool
    has_overlapping_booking: bool


class SearchRequest(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)
    radius_km: float = Field(default=5, gt=0, le=25)
    connector_type: ConnectorType | None = None
    min_power_kw: float | None = Field(default=None, gt=0)
    max_price: float | None = Field(default=None, ge=0)
    start_time: datetime | None = None
    end_time: datetime | None = None

    @model_validator(mode="after")
    def validate_time_window(self) -> "SearchRequest":
        if (self.start_time is None) != (self.end_time is None):
            raise ValueError("start_time and end_time must be provided together")
        if self.start_time is not None and self.end_time is not None:
            if not _is_timezone_aware(self.start_time) or not _is_timezone_aware(self.end_time):
                raise ValueError("start_time and end_time must be timezone-aware")
            if self.end_time <= self.start_time:
                raise ValueError("end_time must be after start_time")
        return self


def _is_timezone_aware(value: datetime) -> bool:
    return value.tzinfo is not None and value.utcoffset() is not None


@dataclass(frozen=True)
class EligibleCandidate:
    candidate: CandidateCharger
    distance_km: float


@dataclass(frozen=True)
class ExcludedCandidate:
    candidate: CandidateCharger
    reasons: list[str]


@dataclass(frozen=True)
class ScoreComponents:
    distance: float
    availability: float
    price: float
    power: float


@dataclass(frozen=True)
class RankedCharger:
    candidate: CandidateCharger
    distance_km: float
    score: float
    components: ScoreComponents
    reasons: list[str]
