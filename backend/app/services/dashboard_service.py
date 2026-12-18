# Signature-only stub. Logic and DynamoDB access are implemented by the
# backend-logic owner. Do not change function names or signatures without
# updating docs/api-contract.md and telling the API owner.

from app.schemas.dashboard import DashboardSummaryResponse


def get_dashboard_summary(user_id: str) -> DashboardSummaryResponse:
    """Return dashboard summary and journey state."""
    raise NotImplementedError
