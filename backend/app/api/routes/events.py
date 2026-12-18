from fastapi import APIRouter, Depends, Path, Query, Response

from app.api.deps import PaginationParams, error_responses
from app.core.auth import CurrentUser, get_current_user
from app.schemas.event import (
    EventCreate,
    EventJoin,
    EventListResponse,
    EventRole,
    EventScope,
    EventStatus,
    EventUpdate,
    EventResponse,
)
from app.services import event_service

router = APIRouter(prefix="/api/v1", tags=["events"])

EVENT_ID = Path(min_length=1, max_length=128)


@router.get(
    "/events",
    response_model=EventListResponse,
    summary="List events",
    description="Lists hosting, attending, or discoverable events.",
    responses=error_responses(401, 422, 500),
)
def list_events(
    scope: EventScope = Query(EventScope.hosting_attending),
    role: EventRole | None = Query(None),
    status: EventStatus | None = Query(None),
    pagination: PaginationParams = Depends(),
    current_user: CurrentUser = Depends(get_current_user),
) -> EventListResponse:
    return event_service.list_events(
        current_user.user_id,
        scope,
        role,
        status,
        pagination.limit,
        pagination.next_token,
    )


@router.post(
    "/events/join",
    response_model=EventResponse,
    status_code=201,
    summary="Join event",
    description="Joins an event using an invite code.",
    responses=error_responses(401, 404, 409, 400, 422, 500),
)
def join_event(
    request: EventJoin,
    current_user: CurrentUser = Depends(get_current_user),
) -> EventResponse:
    return event_service.join_event(current_user.user_id, request.invite_code)


@router.post(
    "/events",
    response_model=EventResponse,
    status_code=201,
    summary="Create event",
    description="Creates an event owned by the current user.",
    responses=error_responses(401, 409, 422, 500),
)
def create_event(
    request: EventCreate,
    current_user: CurrentUser = Depends(get_current_user),
) -> EventResponse:
    return event_service.create_event(current_user.user_id, request)


@router.get(
    "/events/{event_id}",
    response_model=EventResponse,
    summary="Get event",
    description="Returns event details visible to the current user.",
    responses=error_responses(401, 403, 404, 500),
)
def get_event(
    event_id: str = EVENT_ID,
    current_user: CurrentUser = Depends(get_current_user),
) -> EventResponse:
    return event_service.get_event(current_user.user_id, event_id)


@router.patch(
    "/events/{event_id}",
    response_model=EventResponse,
    summary="Update event",
    description="Updates an event owned by the current user.",
    responses=error_responses(401, 403, 404, 409, 422, 500),
)
def update_event(
    request: EventUpdate,
    event_id: str = EVENT_ID,
    current_user: CurrentUser = Depends(get_current_user),
) -> EventResponse:
    return event_service.update_event(current_user.user_id, event_id, request)


@router.delete(
    "/events/{event_id}",
    status_code=204,
    summary="Delete event",
    description="Deletes an event owned by the current user.",
    responses=error_responses(401, 403, 404, 409, 500),
)
def delete_event(
    event_id: str = EVENT_ID,
    current_user: CurrentUser = Depends(get_current_user),
) -> Response:
    event_service.delete_event(current_user.user_id, event_id)
    return Response(status_code=204)


@router.post(
    "/events/{event_id}/leave",
    status_code=204,
    summary="Leave event",
    description="Leaves an event as a participant.",
    responses=error_responses(401, 403, 404, 409, 500),
)
def leave_event(
    event_id: str = EVENT_ID,
    current_user: CurrentUser = Depends(get_current_user),
) -> Response:
    event_service.leave_event(current_user.user_id, event_id)
    return Response(status_code=204)
