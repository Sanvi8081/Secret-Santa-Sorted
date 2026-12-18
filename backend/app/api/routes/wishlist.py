from fastapi import APIRouter, Depends, Path, Response

from app.api.deps import PaginationParams, error_responses
from app.core.auth import CurrentUser, get_current_user
from app.schemas.wishlist import (
    MatchedWishlistResponse,
    WishlistCreate,
    WishlistItemResponse,
    WishlistListResponse,
    WishlistUpdate,
)
from app.services import wishlist_service

router = APIRouter(prefix="/api/v1", tags=["wishlist"])

EVENT_ID = Path(min_length=1, max_length=128)
ITEM_ID = Path(min_length=1, max_length=128)


@router.get(
    "/me/wishlist",
    response_model=WishlistListResponse,
    summary="List my wishlist",
    description="Lists the authenticated user's wishlist.",
    responses=error_responses(401, 422, 500),
)
def list_my_wishlist(
    pagination: PaginationParams = Depends(),
    current_user: CurrentUser = Depends(get_current_user),
) -> WishlistListResponse:
    return wishlist_service.list_my_wishlist(
        current_user.user_id,
        pagination.limit,
        pagination.next_token,
    )


@router.post(
    "/me/wishlist",
    response_model=WishlistItemResponse,
    status_code=201,
    summary="Create wishlist item",
    description="Adds an item to the authenticated user's wishlist.",
    responses=error_responses(401, 409, 422, 500),
)
def create_wishlist_item(
    request: WishlistCreate,
    current_user: CurrentUser = Depends(get_current_user),
) -> WishlistItemResponse:
    return wishlist_service.create_wishlist_item(current_user.user_id, request)


@router.patch(
    "/me/wishlist/{wishlist_item_id}",
    response_model=WishlistItemResponse,
    summary="Update wishlist item",
    description="Updates a wishlist item owned by the authenticated user.",
    responses=error_responses(401, 403, 404, 409, 422, 500),
)
def update_wishlist_item(
    request: WishlistUpdate,
    wishlist_item_id: str = ITEM_ID,
    current_user: CurrentUser = Depends(get_current_user),
) -> WishlistItemResponse:
    return wishlist_service.update_wishlist_item(
        current_user.user_id,
        wishlist_item_id,
        request,
    )


@router.delete(
    "/me/wishlist/{wishlist_item_id}",
    status_code=204,
    summary="Delete wishlist item",
    description="Deletes a wishlist item owned by the authenticated user.",
    responses=error_responses(401, 403, 404, 409, 500),
)
def delete_wishlist_item(
    wishlist_item_id: str = ITEM_ID,
    current_user: CurrentUser = Depends(get_current_user),
) -> Response:
    wishlist_service.delete_wishlist_item(current_user.user_id, wishlist_item_id)
    return Response(status_code=204)


@router.get(
    "/events/{event_id}/matched-wishlist",
    response_model=MatchedWishlistResponse,
    summary="Get matched wishlist",
    description="Returns the matched person's wishlist for an event.",
    responses=error_responses(401, 403, 404, 400, 500),
)
def get_matched_wishlist(
    event_id: str = EVENT_ID,
    current_user: CurrentUser = Depends(get_current_user),
) -> MatchedWishlistResponse:
    return wishlist_service.get_matched_wishlist(current_user.user_id, event_id)
