from enum import Enum

from pydantic import BaseModel, ConfigDict

from app.schemas.event import EventResponse
from app.schemas.notification import NotificationResponse
from app.schemas.wishlist import WishlistItemResponse


class JourneyStep(str, Enum):
    join = "join"
    wishlist = "wishlist"
    draw = "draw"
    reveal = "reveal"
    gift = "gift"


class DashboardSummaryResponse(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [{
                "user_name": "Alex",
                "days_until_next_exchange": 12,
                "journey_step": "reveal",
                "current_event_id": "cabin",
                "exchange_count": 2,
                "draw_complete_count": 1,
                "wishlist_count": 2,
                "exchanges": [],
                "latest_notification": None,
                "wishlist_peek": [],
            }]
        },
    )

    user_name: str
    days_until_next_exchange: int
    journey_step: JourneyStep
    current_event_id: str | None = None
    exchange_count: int
    draw_complete_count: int
    wishlist_count: int
    exchanges: list[EventResponse]
    latest_notification: NotificationResponse | None = None
    wishlist_peek: list[WishlistItemResponse]
