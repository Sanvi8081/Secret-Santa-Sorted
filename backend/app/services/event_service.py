# Signature-only stub. Logic and DynamoDB access are implemented by the
# backend-logic owner. Do not change function names or signatures without
# updating docs/api-contract.md and telling the API owner.

from app.schemas.event import (
    EventCreate,
    EventListResponse,
    EventRole,
    EventScope,
    EventStatus,
    EventUpdate,
    EventResponse,
)


def list_events(
    user_id: str,
    scope: EventScope,
    role: EventRole | None,
    status: EventStatus | None,
    limit: int,
    next_token: str | None,
) -> EventListResponse:
    """List events visible to the current user."""
    raise NotImplementedError


def create_event(user_id: str, request: EventCreate) -> EventResponse:
    """Create an event owned by the current user."""
    raise NotImplementedError


def get_event(user_id: str, event_id: str) -> EventResponse:
    """Return an event visible to the current user."""
    raise NotImplementedError


def update_event(
    user_id: str,
    event_id: str,
    request: EventUpdate,
) -> EventResponse:
    """Update an event owned by the current user."""
    raise NotImplementedError


def delete_event(user_id: str, event_id: str) -> None:
    """Delete an event owned by the current user."""
    raise NotImplementedError


def join_event(user_id: str, invite_code: str) -> EventResponse:
    """Join an event using an invite code."""
    raise NotImplementedError


def leave_event(user_id: str, event_id: str) -> None:
    """Leave an event as a participant."""
    raise NotImplementedError
