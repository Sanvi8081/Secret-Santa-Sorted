from fastapi import APIRouter, Depends

from app.api.deps import error_responses
from app.core.auth import CurrentUser, get_current_user
from app.schemas.user import SettingsResponse, SettingsUpdate, UserResponse, UserUpdate
from app.services import user_service

router = APIRouter(prefix="/api/v1", tags=["users"])


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get current user",
    description="Returns the authenticated user's profile.",
    responses=error_responses(401, 404, 500),
)
def get_me(
    current_user: CurrentUser = Depends(get_current_user),
) -> UserResponse:
    return user_service.get_user(
        current_user.user_id,
        name=current_user.name,
        email=current_user.email,
    )


@router.patch(
    "/me",
    response_model=UserResponse,
    summary="Update current user",
    description="Updates the authenticated user's profile.",
    responses=error_responses(401, 404, 409, 422, 500),
)
def update_me(
    request: UserUpdate,
    current_user: CurrentUser = Depends(get_current_user),
) -> UserResponse:
    return user_service.update_user(
        current_user.user_id,
        request,
        name=current_user.name,
        email=current_user.email,
    )


@router.get(
    "/me/settings",
    response_model=SettingsResponse,
    summary="Get notification settings",
    description="Returns the authenticated user's notification settings.",
    responses=error_responses(401, 404, 500),
)
def get_settings(
    current_user: CurrentUser = Depends(get_current_user),
) -> SettingsResponse:
    return user_service.get_settings(current_user.user_id)


@router.patch(
    "/me/settings",
    response_model=SettingsResponse,
    summary="Update notification settings",
    description="Updates the authenticated user's notification settings.",
    responses=error_responses(401, 404, 422, 500),
)
def update_settings(
    request: SettingsUpdate,
    current_user: CurrentUser = Depends(get_current_user),
) -> SettingsResponse:
    return user_service.update_settings(current_user.user_id, request)
