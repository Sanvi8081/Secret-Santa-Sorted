# Signature-only stub. Logic and DynamoDB access are implemented by the
# backend-logic owner. Do not change function names or signatures without
# updating docs/api-contract.md and telling the API owner.

from app.schemas.wishlist import (
    MatchedWishlistResponse,
    WishlistCreate,
    WishlistItemResponse,
    WishlistListResponse,
    WishlistUpdate,
)


def list_my_wishlist(
    user_id: str,
    limit: int,
    next_token: str | None,
) -> WishlistListResponse:
    """List the current user's wishlist."""
    raise NotImplementedError


def create_wishlist_item(
    user_id: str,
    request: WishlistCreate,
) -> WishlistItemResponse:
    """Create a wishlist item for the current user."""
    raise NotImplementedError


def update_wishlist_item(
    user_id: str,
    wishlist_item_id: str,
    request: WishlistUpdate,
) -> WishlistItemResponse:
    """Update a wishlist item owned by the current user."""
    raise NotImplementedError


def delete_wishlist_item(
    user_id: str,
    wishlist_item_id: str,
) -> None:
    """Delete a wishlist item owned by the current user."""
    raise NotImplementedError


def get_matched_wishlist(
    user_id: str,
    event_id: str,
) -> MatchedWishlistResponse:
    """Return the matched user's wishlist for an event."""
    raise NotImplementedError
