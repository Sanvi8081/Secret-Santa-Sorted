# Signature-only stub. Logic and DynamoDB access are implemented by the
# backend-logic owner. Do not change function names or signatures without
# updating docs/api-contract.md and telling the API owner.

from app.schemas.participant import ParticipantListResponse


def list_participants(
    user_id: str,
    event_id: str,
    limit: int,
    next_token: str | None,
) -> ParticipantListResponse:
    """List participants visible to the current user."""
    raise NotImplementedError


def remove_participant(
    user_id: str,
    event_id: str,
    participant_id: str,
) -> None:
    """Remove a participant from an event."""
    raise NotImplementedError
