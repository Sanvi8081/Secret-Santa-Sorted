from fastapi import APIRouter, Depends, Path

from app.api.deps import error_responses
from app.core.auth import CurrentUser, get_current_user
from app.schemas.assignment import AssignmentResponse, DrawResponse, SecretSantaResponse
from app.services import assignment_service

router = APIRouter(prefix="/api/v1", tags=["assignments"])

EVENT_ID = Path(min_length=1, max_length=128)


@router.post(
    "/events/{event_id}/draw",
    response_model=DrawResponse,
    summary="Draw names",
    description="Draws names for an event.",
    responses=error_responses(401, 403, 404, 409, 400, 500),
)
def draw_names(
    event_id: str = EVENT_ID,
    current_user: CurrentUser = Depends(get_current_user),
) -> DrawResponse:
    return assignment_service.draw_names(current_user.user_id, event_id)


@router.get(
    "/events/{event_id}/assignment",
    response_model=AssignmentResponse,
    summary="Get assignment",
    description="Returns the current user's assignment.",
    responses=error_responses(401, 403, 404, 400, 500),
)
def get_assignment(
    event_id: str = EVENT_ID,
    current_user: CurrentUser = Depends(get_current_user),
) -> AssignmentResponse:
    return assignment_service.get_assignment(current_user.user_id, event_id)


@router.post(
    "/events/{event_id}/assignment/reveal",
    response_model=AssignmentResponse,
    summary="Reveal assignment",
    description="Marks the current user's assignment revealed.",
    responses=error_responses(401, 403, 404, 409, 400, 500),
)
def reveal_assignment(
    event_id: str = EVENT_ID,
    current_user: CurrentUser = Depends(get_current_user),
) -> AssignmentResponse:
    return assignment_service.reveal_assignment(current_user.user_id, event_id)


@router.get(
    "/events/{event_id}/secret-santa",
    response_model=SecretSantaResponse,
    summary="Get Secret Santa",
    description="Returns who selected the current user.",
    responses=error_responses(401, 403, 404, 400, 500),
)
def get_secret_santa(
    event_id: str = EVENT_ID,
    current_user: CurrentUser = Depends(get_current_user),
) -> SecretSantaResponse:
    return assignment_service.get_secret_santa(current_user.user_id, event_id)
