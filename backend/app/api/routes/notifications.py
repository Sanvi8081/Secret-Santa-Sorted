from fastapi import APIRouter, Depends, Path, Response

from app.api.deps import PaginationParams, error_responses
from app.core.auth import CurrentUser, get_current_user
from app.schemas.notification import NotificationListResponse, UnreadCountResponse
from app.services import notification_service

router = APIRouter(prefix="/api/v1", tags=["notifications"])

NOTIFICATION_ID = Path(min_length=1, max_length=128)


@router.get(
    "/notifications",
    response_model=NotificationListResponse,
    summary="List notifications",
    description="Lists the current user's notifications.",
    responses=error_responses(401, 422, 500),
)
def list_notifications(
    pagination: PaginationParams = Depends(),
    current_user: CurrentUser = Depends(get_current_user),
) -> NotificationListResponse:
    return notification_service.list_notifications(
        current_user.user_id,
        pagination.limit,
        pagination.next_token,
    )


@router.get(
    "/notifications/unread-count",
    response_model=UnreadCountResponse,
    summary="Get unread count",
    description="Returns the current unread notification count.",
    responses=error_responses(401, 500),
)
def get_unread_count(
    current_user: CurrentUser = Depends(get_current_user),
) -> UnreadCountResponse:
    return notification_service.get_unread_count(current_user.user_id)


@router.post(
    "/notifications/{notification_id}/read",
    status_code=204,
    summary="Mark notification read",
    description="Marks one notification read.",
    responses=error_responses(401, 403, 404, 500),
)
def mark_notification_read(
    notification_id: str = NOTIFICATION_ID,
    current_user: CurrentUser = Depends(get_current_user),
) -> Response:
    notification_service.mark_notification_read(
        current_user.user_id,
        notification_id,
    )
    return Response(status_code=204)


@router.post(
    "/notifications/read-all",
    status_code=204,
    summary="Mark all notifications read",
    description="Marks all notifications read.",
    responses=error_responses(401, 500),
)
def mark_all_read(
    current_user: CurrentUser = Depends(get_current_user),
) -> Response:
    notification_service.mark_all_read(current_user.user_id)
    return Response(status_code=204)
