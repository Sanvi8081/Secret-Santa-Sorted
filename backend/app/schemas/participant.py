from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import PaginatedResponse


class ParticipantRole(str, Enum):
    host = "host"
    participant = "participant"


class ParticipantResponse(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [{
                "participant_id": "participant-1",
                "name": "Alex Noel",
                "email": "alex@example.com",
                "role": "host",
                "is_current_user": True,
                "joined_at": "2026-12-01T12:00:00Z",
            }]
        },
    )

    participant_id: str
    name: str
    email: str
    role: ParticipantRole
    is_current_user: bool
    joined_at: datetime


class ParticipantListResponse(PaginatedResponse[ParticipantResponse]):
    pass
