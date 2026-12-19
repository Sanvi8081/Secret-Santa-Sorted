import logging
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from botocore.exceptions import ClientError

from app.api.routes.assignments import router as assignments_router
from app.api.routes.dashboard import router as dashboard_router
from app.api.routes.events import router as events_router
from app.api.routes.health import router as health_router
from app.api.routes.notifications import router as notifications_router
from app.api.routes.participants import router as participants_router
from app.api.routes.users import router as users_router
from app.api.routes.wishlist import router as wishlist_router
from app.config import get_settings
from app.core.auth import AuthenticationError
from app.core.exceptions import (
    BusinessRuleError,
    ConflictError,
    DomainError,
    ForbiddenError,
    NotFoundError,
)

settings = get_settings()

logging.basicConfig(level=settings.log_level.upper())
logger = logging.getLogger(__name__)

is_prod = settings.environment == "prod"
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    root_path=settings.api_root_path,
    docs_url=None if is_prod else "/docs",
    redoc_url=None if is_prod else "/redoc",
    openapi_url=None if is_prod else "/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept", "X-Dev-User-Id"],
)

app.include_router(health_router)
app.include_router(dashboard_router)
app.include_router(users_router)
app.include_router(events_router)
app.include_router(participants_router)
app.include_router(wishlist_router)
app.include_router(assignments_router)
app.include_router(notifications_router)


def _domain_status(error: DomainError) -> int:
    if isinstance(error, NotFoundError):
        return 404
    if isinstance(error, ForbiddenError):
        return 403
    if isinstance(error, ConflictError):
        return 409
    if isinstance(error, BusinessRuleError):
        return 400
    return 500


@app.exception_handler(AuthenticationError)
async def authentication_error_handler(
    request: Request,
    exc: AuthenticationError,
) -> JSONResponse:
    return JSONResponse(
        status_code=401,
        content={"detail": exc.message, "code": exc.code},
        headers={"WWW-Authenticate": "Bearer"},
    )


@app.exception_handler(DomainError)
async def domain_error_handler(request: Request, exc: DomainError) -> JSONResponse:
    status_code = _domain_status(exc)
    if status_code == 500:
        logger.exception(
            "Unhandled domain error for %s %s",
            request.method,
            request.url.path,
            exc_info=exc,
        )
    return JSONResponse(
        status_code=status_code,
        content={"detail": exc.message, "code": exc.code},
    )


@app.exception_handler(ClientError)
async def dynamodb_error_handler(request: Request, exc: ClientError) -> JSONResponse:
    code = exc.response.get("Error", {}).get("Code", "")
    if code in {"ConditionalCheckFailedException", "TransactionCanceledException"}:
        status, detail, error_code = 409, "The operation could not be completed due to a concurrent change", "CONFLICT"
    elif code == "ResourceNotFoundException":
        status, detail, error_code = 404, "Required database resource was not found", "NOT_FOUND"
    elif code == "ValidationException":
        status, detail, error_code = 400, "The database rejected the operation", "BUSINESS_RULE"
    elif code == "ProvisionedThroughputExceededException":
        status, detail, error_code = 500, "The database is temporarily busy", "INTERNAL_ERROR"
    else:
        status, detail, error_code = 500, "An unexpected database error occurred", "INTERNAL_ERROR"
    return JSONResponse(status_code=status, content={"detail": detail, "code": error_code})


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled error for %s %s", request.method, request.url.path, exc_info=exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error", "code": "INTERNAL_ERROR"},
    )
