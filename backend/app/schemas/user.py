from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

class UserUpdate(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [{"name": "Alex Noel", "email": "alex@example.com", "description": "Big fan of thoughtful gifts."}]
        },
    )

    name: str | None = Field(default=None, min_length=1, max_length=120)
    email: str | None = Field(
        default=None,
        min_length=3,
        max_length=320,
        pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$",
    )
    description: str | None = Field(default=None, max_length=500)


class UserResponse(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [{
                "user_id": "user-1",
                "name": "Alex Noel",
                "email": "alex@example.com",
                "description": "Big fan of thoughtful gifts.",
                "created_at": "2026-12-01T12:00:00Z",
                "updated_at": "2026-12-10T12:00:00Z",
            }]
        },
    )

    user_id: str
    name: str
    email: str
    description: str | None = None
    created_at: datetime
    updated_at: datetime


class SettingsUpdate(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [{"exchange_reminders": True, "invitation_updates": True, "wishlist_updates": False}]
        },
    )

    exchange_reminders: bool | None = None
    invitation_updates: bool | None = None
    wishlist_updates: bool | None = None


class SettingsResponse(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [{"exchange_reminders": True, "invitation_updates": True, "wishlist_updates": False}]
        },
    )

    exchange_reminders: bool
    invitation_updates: bool
    wishlist_updates: bool
