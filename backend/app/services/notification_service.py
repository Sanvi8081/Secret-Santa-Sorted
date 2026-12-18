# Signature-only stub. Logic and DynamoDB access are implemented by the
# backend-logic owner. Do not change function names or signatures without
# updating docs/api-contract.md and telling the API owner.

from app.schemas.notification import NotificationListResponse, UnreadCountResponse


def list_notifications(
    user_id: str,
    limit: int,
    next_token: str | None,
) -> NotificationListResponse:
    """List the current user's notifications."""
    raise NotImplementedError


def get_unread_count(user_id: str) -> UnreadCountResponse:
    """Return the current unread notification count."""
    raise NotImplementedError


def mark_notification_read(
    user_id: str,
    notification_id: str,
) -> None:
    """Mark one owned notification read."""
    raise NotImplementedError


def mark_all_read(user_id: str) -> None:
    """Mark all owned notifications read."""
    raise NotImplementedError
