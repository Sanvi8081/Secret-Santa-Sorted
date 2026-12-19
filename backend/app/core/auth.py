import logging

from fastapi import Depends, Request
from pydantic import BaseModel, ConfigDict, Field

from app.config import Settings, get_settings

logger = logging.getLogger(__name__)


class AuthenticationError(Exception):
    code = "UNAUTHORIZED"

    def __init__(self, message: str = "Authentication is required") -> None:
        super().__init__(message)
        self.message = message


class CurrentUser(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_id: str = Field(min_length=1, max_length=128)
    email: str | None = Field(default=None, max_length=320)
    name: str | None = Field(default=None, max_length=120)


def _unauthorized() -> AuthenticationError:
    return AuthenticationError()


def get_current_user(
    request: Request,
    settings: Settings = Depends(get_settings),
) -> CurrentUser:
    """Return the authenticated user from API Gateway JWT claims."""
    if settings.environment != "local" and settings.allow_dev_auth:
        logger.warning("ALLOW_DEV_AUTH is ignored outside the local environment")

    if settings.environment == "local" and settings.allow_dev_auth:
        dev_user_id = request.headers.get("X-Dev-User-Id")
        normalized_dev_user_id = dev_user_id.strip() if dev_user_id else ""
        if normalized_dev_user_id:
            return CurrentUser(user_id=normalized_dev_user_id)


    aws_event = request.scope.get("aws.event")
    if not isinstance(aws_event, dict):
        raise _unauthorized()

    request_context = aws_event.get("requestContext")
    if not isinstance(request_context, dict):
        raise _unauthorized()

    authorizer = request_context.get("authorizer")
    if not isinstance(authorizer, dict):
        raise _unauthorized()

    # REST API Cognito authorizer format
    claims = authorizer.get("claims")

    # Also support HTTP API JWT authorizer format
    if not isinstance(claims, dict):
        jwt = authorizer.get("jwt")
        if isinstance(jwt, dict):
            claims = jwt.get("claims")

    if not isinstance(claims, dict):
        raise _unauthorized()

    user_id = claims.get("sub")
    if not isinstance(user_id, str) or not user_id.strip():
        raise _unauthorized()

    email = claims.get("email")
    name = claims.get("name")

    return CurrentUser(
        user_id=user_id.strip(),
        email=email if isinstance(email, str) else None,
        name=name if isinstance(name, str) else None,
    )

