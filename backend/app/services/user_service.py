# Signature-only stub. Logic and DynamoDB access are implemented by the
# backend-logic owner. Do not change function names or signatures without
# updating docs/api-contract.md and telling the API owner.

from app.schemas.user import SettingsResponse, SettingsUpdate, UserResponse, UserUpdate


def get_user(user_id: str) -> UserResponse:
    """Return the current user's profile."""
    raise NotImplementedError


def update_user(user_id: str, update: UserUpdate) -> UserResponse:
    """Update the current user's profile."""
    raise NotImplementedError


def get_settings(user_id: str) -> SettingsResponse:
    """Return the current user's notification settings."""
    raise NotImplementedError


def update_settings(user_id: str, update: SettingsUpdate) -> SettingsResponse:
    """Update the current user's notification settings."""
    raise NotImplementedError
