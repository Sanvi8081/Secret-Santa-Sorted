from fastapi import APIRouter, Depends

from app.api.deps import error_responses
from app.core.auth import CurrentUser, get_current_user
from app.schemas.dashboard import DashboardSummaryResponse
from app.services import dashboard_service

router = APIRouter(prefix="/api/v1", tags=["dashboard"])


@router.get(
    "/dashboard",
    response_model=DashboardSummaryResponse,
    summary="Get dashboard summary",
    description="Returns the current user's dashboard and journey state.",
    responses=error_responses(401, 404, 500),
)
def get_dashboard(
    current_user: CurrentUser = Depends(get_current_user),
) -> DashboardSummaryResponse:
    return dashboard_service.get_dashboard_summary(current_user.user_id)
