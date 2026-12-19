from fastapi import APIRouter, Depends, Path, Response

from app.api.deps import PaginationParams, error_responses
from app.core.auth import CurrentUser, get_current_user
from app.schemas.participant import ParticipantListResponse
from app.services import participant_service

router = APIRouter(prefix="/api/v1", tags=["participants"])

EVENT_ID = Path(min_length=1, max_length=128)
PARTICIPANT_ID = Path(min_length=1, max_length=128)


@router.get(
    "/events/{event_id}/participants",
    response_model=ParticipantListResponse,
    summary="List participants",
    description="Lists participants visible to the current user.",
    responses=error_responses(401, 403, 404, 422, 500),
)
def list_participants(
    event_id: str = EVENT_ID,
    pagination: PaginationParams = Depends(),
    current_user: CurrentUser = Depends(get_current_user),
) -> ParticipantListResponse:
    return participant_service.list_participants(
        current_user.user_id,
        event_id,
        pagination.limit,
        pagination.next_token,
    )


@router.delete(
    "/events/{event_id}/participants/{participant_id}",
    status_code=204,
    summary="Remove participant",
    description="Removes a participant from an event.",
    responses=error_responses(401, 403, 404, 409, 500),
)
def remove_participant(
    event_id: str = EVENT_ID,
    participant_id: str = PARTICIPANT_ID,
    current_user: CurrentUser = Depends(get_current_user),
) -> Response:
    participant_service.remove_participant(
        current_user.user_id,
        event_id,
        participant_id,
    )
    return Response(status_code=204)
