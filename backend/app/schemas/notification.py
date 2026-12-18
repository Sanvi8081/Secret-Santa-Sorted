from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict

from app.schemas.common import PaginatedResponse


class NotificationType(str, Enum):
    assignment_ready = "assignment_ready"
    exchange_upcoming = "exchange_upcoming"
    wishlist_updated = "wishlist_updated"
    invitation = "invitation"


class NotificationResponse(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [{
                "notification_id": "notification-1",
                "type": "assignment_ready",
                "title": "Your match is ready!",
                "message": "The names have been drawn for Christmas at the Cabin.",
                "event_id": "cabin",
                "read": False,
                "created_at": "2026-12-10T12:00:00Z",
            }]
        },
    )

    notification_id: str
    type: NotificationType
    title: str
    message: str
    event_id: str | None = None
    read: bool
    created_at: datetime


class NotificationListResponse(PaginatedResponse[NotificationResponse]):
    pass


class UnreadCountResponse(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={"examples": [{"unread_count": 2}]},
    )

    unread_count: int
