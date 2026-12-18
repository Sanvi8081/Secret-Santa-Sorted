from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import PaginatedResponse


class WishlistTag(str, Enum):
    most_wanted = "most_wanted"
    nice_to_have = "nice_to_have"


class WishlistCreate(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [{
                "title": "Cabin Knit Socks",
                "description": "A little extra warmth for slow winter mornings.",
                "price": 18.0,
                "tag": "most_wanted",
                "image": "🧦",
            }]
        },
    )

    title: str = Field(min_length=1, max_length=120)
    description: str = Field(default="", max_length=1000)
    price: float = Field(ge=0, le=1_000_000)
    tag: WishlistTag
    image: str = Field(default="", max_length=500)


class WishlistUpdate(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={"examples": [{"price": 20.0}]},
    )

    title: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    price: float | None = Field(default=None, ge=0, le=1_000_000)
    tag: WishlistTag | None = None
    image: str | None = Field(default=None, max_length=500)


class WishlistItemResponse(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [{
                "wishlist_item_id": "item-1",
                "title": "Cabin Knit Socks",
                "description": "A little extra warmth for slow winter mornings.",
                "price": 18.0,
                "tag": "most_wanted",
                "image": "🧦",
                "created_at": "2026-12-01T12:00:00Z",
                "updated_at": "2026-12-01T12:00:00Z",
            }]
        },
    )

    wishlist_item_id: str
    title: str
    description: str
    price: float
    tag: WishlistTag
    image: str
    created_at: datetime
    updated_at: datetime


class WishlistListResponse(PaginatedResponse[WishlistItemResponse]):
    pass


class MatchedWishlistResponse(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [{
                "event_id": "cabin",
                "matched_user_name": "Jamie Parker",
                "budget": 35.0,
                "items": [],
            }]
        },
    )

    event_id: str
    matched_user_name: str
    budget: float
    items: list[WishlistItemResponse]
