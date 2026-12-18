from fastapi import Query

from app.schemas.common import ErrorResponse


class PaginationParams:
    def __init__(
        self,
        limit: int = Query(default=20, ge=1, le=100),
        next_token: str | None = Query(default=None, max_length=2048),
    ) -> None:
        self.limit = limit
        self.next_token = next_token


def error_responses(*status_codes: int) -> dict[int, dict[str, object]]:
    return {
        status_code: {
            "model": ErrorResponse,
            "description": "Standard API error response",
        }
        for status_code in status_codes
    }
