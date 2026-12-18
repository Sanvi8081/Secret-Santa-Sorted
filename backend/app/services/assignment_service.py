# Signature-only stub. Logic and DynamoDB access are implemented by the
# backend-logic owner. Do not change function names or signatures without
# updating docs/api-contract.md and telling the API owner.

from app.schemas.assignment import AssignmentResponse, DrawResponse, SecretSantaResponse


def draw_names(user_id: str, event_id: str) -> DrawResponse:
    """Draw names for an event."""
    raise NotImplementedError


def get_assignment(user_id: str, event_id: str) -> AssignmentResponse:
    """Get the current user's assignment."""
    raise NotImplementedError


def reveal_assignment(user_id: str, event_id: str) -> AssignmentResponse:
    """Mark the current user's assignment revealed."""
    raise NotImplementedError


def get_secret_santa(user_id: str, event_id: str) -> SecretSantaResponse:
    """Get who selected the current user."""
    raise NotImplementedError
