from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class AssignmentResponse(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [{
                "event_id": "cabin",
                "matched_user_id": "user-2",
                "matched_user_name": "Jamie Parker",
                "budget": 35.0,
                "revealed": False,
                "revealed_at": None,
            }]
        },
    )

    event_id: str
    matched_user_id: str
    matched_user_name: str
    budget: float = Field(ge=0)
    revealed: bool
    revealed_at: datetime | None = None


class SecretSantaResponse(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [{
                "event_id": "cabin",
                "secret_santa_name": "Taylor Blake",
                "revealed": False,
                "revealed_at": None,
            }]
        },
    )

    event_id: str
    secret_santa_name: str
    revealed: bool
    revealed_at: datetime | None = None


class DrawResponse(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [{
                "event_id": "cabin",
                "drawn_at": "2026-12-10T12:00:00Z",
                "participant_count": 5,
            }]
        },
    )

    event_id: str
    drawn_at: datetime
    participant_count: int = Field(ge=0)
