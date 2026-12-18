from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.common import PaginatedResponse


class EventScope(str, Enum):
    hosting_attending = "hosting_attending"
    discover = "discover"


class EventStatus(str, Enum):
    waiting_for_draw = "waiting_for_draw"
    names_drawn = "names_drawn"


class EventRole(str, Enum):
    hosting = "hosting"
    attending = "attending"


class EventCreate(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [{
                "name": "Christmas at the Cabin",
                "description": "Our annual cozy cabin exchange.",
                "event_date": "2027-01-10T18:00:00Z",
                "budget": 35.0,
            }]
        },
    )

    name: str = Field(min_length=1, max_length=120)
    description: str = Field(default="", max_length=1000)
    event_date: datetime
    budget: float = Field(ge=0, le=1_000_000)

    @field_validator("event_date")
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            raise ValueError("event_date must include a UTC offset")
        return value


class EventUpdate(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={"examples": [{"budget": 40.0}]},
    )

    name: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    event_date: datetime | None = None
    budget: float | None = Field(default=None, ge=0, le=1_000_000)

    @field_validator("event_date")
    @classmethod
    def require_timezone(cls, value: datetime | None) -> datetime | None:
        if value is not None and value.tzinfo is None:
            raise ValueError("event_date must include a UTC offset")
        return value


class EventJoin(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={"examples": [{"invite_code": "MERRY26"}]},
    )

    invite_code: str = Field(min_length=3, max_length=64)


class EventResponse(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [{
                "event_id": "cabin",
                "name": "Christmas at the Cabin",
                "description": "Our annual cozy cabin exchange.",
                "event_date": "2027-01-10T18:00:00Z",
                "budget": 35.0,
                "participant_count": 5,
                "status": "names_drawn",
                "role": "hosting",
                "drawn": True,
                "invite_code": "CABIN25",
                "created_at": "2026-12-01T12:00:00Z",
                "updated_at": "2026-12-10T12:00:00Z",
            }]
        },
    )

    event_id: str
    name: str
    description: str
    event_date: datetime
    budget: float
    participant_count: int = Field(ge=0)
    status: EventStatus
    role: EventRole
    drawn: bool
    invite_code: str | None = None
    created_at: datetime
    updated_at: datetime


class EventListResponse(PaginatedResponse[EventResponse]):
    pass
