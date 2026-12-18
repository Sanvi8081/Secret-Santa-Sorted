from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient
from starlette.requests import Request

from app.config import Settings
from app.core.auth import AuthenticationError, CurrentUser, get_current_user
from app.core.exceptions import (
    BusinessRuleError,
    ConflictError,
    ForbiddenError,
    NotFoundError,
)
from app.main import app
from app.services import (
    assignment_service,
    dashboard_service,
    event_service,
    notification_service,
    participant_service,
    user_service,
    wishlist_service,
)

client = TestClient(app)

UTC_NOW = datetime(2027, 1, 1, tzinfo=timezone.utc)

EVENT_RESPONSE = {
    "event_id": "cabin",
    "name": "Christmas at the Cabin",
    "description": "Our annual cozy cabin exchange.",
    "event_date": "2027-01-10T18:00:00Z",
    "budget": 35.0,
    "participant_count": 5,
    "status": "names_drawn",
    "role": "hosting",
    "drawn": True,
    "invite_code": "CABIN25",
    "created_at": "2026-12-01T12:00:00Z",
    "updated_at": "2026-12-10T12:00:00Z",
}

USER_RESPONSE = {
    "user_id": "test-user",
    "name": "Alex Noel",
    "email": "alex@example.com",
    "description": "A thoughtful gift giver.",
    "created_at": "2026-12-01T12:00:00Z",
    "updated_at": "2026-12-10T12:00:00Z",
}

SETTINGS_RESPONSE = {
    "exchange_reminders": True,
    "invitation_updates": True,
    "wishlist_updates": False,
}

WISHLIST_ITEM = {
    "wishlist_item_id": "item-1",
    "title": "Cabin Knit Socks",
    "description": "Warm winter socks.",
    "price": 18.0,
    "tag": "most_wanted",
    "image": "🧦",
    "created_at": "2026-12-01T12:00:00Z",
    "updated_at": "2026-12-01T12:00:00Z",
}

NOTIFICATION = {
    "notification_id": "notification-1",
    "type": "assignment_ready",
    "title": "Your match is ready!",
    "message": "The names have been drawn.",
    "event_id": "cabin",
    "read": False,
    "created_at": "2026-12-10T12:00:00Z",
}

SUCCESS_CASES = [
    ("GET", "/api/v1/dashboard", None, dashboard_service, "get_dashboard_summary", {
        "user_name": "Alex",
        "days_until_next_exchange": 12,
        "journey_step": "reveal",
        "current_event_id": "cabin",
        "exchange_count": 2,
        "draw_complete_count": 1,
        "wishlist_count": 2,
        "exchanges": [],
        "latest_notification": None,
        "wishlist_peek": [],
    }, 200),
    ("GET", "/api/v1/me", None, user_service, "get_user", USER_RESPONSE, 200),
    ("PATCH", "/api/v1/me", {"name": "Alex Noel"}, user_service, "update_user", USER_RESPONSE, 200),
    ("GET", "/api/v1/me/settings", None, user_service, "get_settings", SETTINGS_RESPONSE, 200),
    ("PATCH", "/api/v1/me/settings", {"exchange_reminders": False}, user_service, "update_settings", SETTINGS_RESPONSE, 200),
    ("GET", "/api/v1/events", None, event_service, "list_events", {"items": [], "next_token": None}, 200),
    ("POST", "/api/v1/events/join", {"invite_code": "MERRY26"}, event_service, "join_event", EVENT_RESPONSE, 201),
    ("POST", "/api/v1/events", {
        "name": "Christmas at the Cabin",
        "description": "Our annual cozy cabin exchange.",
        "event_date": "2027-01-10T18:00:00Z",
        "budget": 35.0,
    }, event_service, "create_event", EVENT_RESPONSE, 201),
    ("GET", "/api/v1/events/cabin", None, event_service, "get_event", EVENT_RESPONSE, 200),
    ("PATCH", "/api/v1/events/cabin", {"budget": 40.0}, event_service, "update_event", EVENT_RESPONSE, 200),
    ("DELETE", "/api/v1/events/cabin", None, event_service, "delete_event", None, 204),
    ("POST", "/api/v1/events/cabin/leave", None, event_service, "leave_event", None, 204),
    ("GET", "/api/v1/events/cabin/participants", None, participant_service, "list_participants", {"items": [], "next_token": None}, 200),
    ("DELETE", "/api/v1/events/cabin/participants/user-2", None, participant_service, "remove_participant", None, 204),
    ("GET", "/api/v1/me/wishlist", None, wishlist_service, "list_my_wishlist", {"items": [], "next_token": None}, 200),
    ("POST", "/api/v1/me/wishlist", {
        "title": "Cabin Knit Socks",
        "description": "Warm winter socks.",
        "price": 18.0,
        "tag": "most_wanted",
        "image": "🧦",
    }, wishlist_service, "create_wishlist_item", WISHLIST_ITEM, 201),
    ("PATCH", "/api/v1/me/wishlist/item-1", {"price": 20.0}, wishlist_service, "update_wishlist_item", WISHLIST_ITEM, 200),
    ("DELETE", "/api/v1/me/wishlist/item-1", None, wishlist_service, "delete_wishlist_item", None, 204),
    ("GET", "/api/v1/events/cabin/matched-wishlist", None, wishlist_service, "get_matched_wishlist", {
        "event_id": "cabin",
        "matched_user_name": "Jamie Parker",
        "budget": 35.0,
        "items": [],
    }, 200),
    ("POST", "/api/v1/events/cabin/draw", None, assignment_service, "draw_names", {
        "event_id": "cabin",
        "drawn_at": "2026-12-10T12:00:00Z",
        "participant_count": 5,
    }, 200),
    ("GET", "/api/v1/events/cabin/assignment", None, assignment_service, "get_assignment", {
        "event_id": "cabin",
        "matched_user_id": "user-2",
        "matched_user_name": "Jamie Parker",
        "budget": 35.0,
        "revealed": False,
        "revealed_at": None,
    }, 200),
    ("POST", "/api/v1/events/cabin/assignment/reveal", None, assignment_service, "reveal_assignment", {
        "event_id": "cabin",
        "matched_user_id": "user-2",
        "matched_user_name": "Jamie Parker",
        "budget": 35.0,
        "revealed": True,
        "revealed_at": "2026-12-10T12:00:00Z",
    }, 200),
    ("GET", "/api/v1/events/cabin/secret-santa", None, assignment_service, "get_secret_santa", {
        "event_id": "cabin",
        "secret_santa_name": "Taylor Blake",
        "revealed": False,
        "revealed_at": None,
    }, 200),
    ("GET", "/api/v1/notifications", None, notification_service, "list_notifications", {"items": [], "next_token": None}, 200),
    ("GET", "/api/v1/notifications/unread-count", None, notification_service, "get_unread_count", {"unread_count": 2}, 200),
    ("POST", "/api/v1/notifications/notification-1/read", None, notification_service, "mark_notification_read", None, 204),
    ("POST", "/api/v1/notifications/read-all", None, notification_service, "mark_all_read", None, 204),
]


@pytest.fixture(autouse=True)
def clear_dependency_overrides():
    app.dependency_overrides.clear()
    yield
    app.dependency_overrides.clear()


def override_current_user() -> None:
    app.dependency_overrides[get_current_user] = lambda: CurrentUser(
        user_id="test-user",
        email="alex@example.com",
        name="Alex Noel",
    )


@pytest.mark.parametrize(
    "method,path,body,module,function_name,response,status",
    SUCCESS_CASES,
)
def test_protected_endpoint_success(
    monkeypatch,
    method,
    path,
    body,
    module,
    function_name,
    response,
    status,
) -> None:
    override_current_user()
    monkeypatch.setattr(module, function_name, lambda *args, **kwargs: response)

    result = client.request(method, path, json=body)

    assert result.status_code == status
    if status != 204:
        assert result.json() == response


@pytest.mark.parametrize(
    "method,path,body,module,function_name,response,status",
    SUCCESS_CASES,
)
def test_protected_endpoint_requires_auth(
    method,
    path,
    body,
    module,
    function_name,
    response,
    status,
) -> None:
    result = client.request(method, path, json=body)

    assert result.status_code == 401
    assert result.json() == {
        "detail": "Authentication is required",
        "code": "UNAUTHORIZED",
    }


@pytest.mark.parametrize(
    "method,path,body",
    [
        ("PATCH", "/api/v1/me", {"unknown": "value"}),
        ("PATCH", "/api/v1/me/settings", {"unknown": "value"}),
        ("GET", "/api/v1/events?limit=0", None),
        ("POST", "/api/v1/events", {
            "name": "Test",
            "event_date": "2027-01-10T18:00:00Z",
            "budget": -1,
        }),
        ("POST", "/api/v1/events/join", {"invite_code": "x"}),
        ("PATCH", "/api/v1/events/cabin", {"budget": -1}),
        ("GET", "/api/v1/events/cabin/participants?limit=0", None),
        ("GET", "/api/v1/me/wishlist?limit=0", None),
        ("POST", "/api/v1/me/wishlist", {
            "title": "Test",
            "price": -1,
            "tag": "most_wanted",
        }),
        ("PATCH", "/api/v1/me/wishlist/item-1", {"unknown": "value"}),
        ("GET", "/api/v1/notifications?limit=0", None),
    ],
)
def test_invalid_input_returns_422(method, path, body) -> None:
    override_current_user()

    result = client.request(method, path, json=body)

    assert result.status_code == 422


@pytest.mark.parametrize(
    "module,function_name,error,status",
    [
        (user_service, "get_user", NotFoundError("Profile not found"), 404),
        (event_service, "get_event", ForbiddenError("Not allowed"), 403),
        (event_service, "create_event", ConflictError("Already exists"), 409),
        (event_service, "join_event", BusinessRuleError("Cannot join"), 400),
    ],
)
def test_domain_errors_map_to_status(
    monkeypatch,
    module,
    function_name,
    error,
    status,
) -> None:
    override_current_user()

    def raise_error(*args, **kwargs):
        raise error

    monkeypatch.setattr(module, function_name, raise_error)
    path = {
        "get_user": "/api/v1/me",
        "get_event": "/api/v1/events/cabin",
        "create_event": "/api/v1/events",
        "join_event": "/api/v1/events/join",
    }[function_name]
    method = "POST" if function_name in {"create_event", "join_event"} else "GET"
    body = (
        {
            "name": "Test",
            "event_date": "2027-01-10T18:00:00Z",
            "budget": 35,
        }
        if function_name == "create_event"
        else {"invite_code": "MERRY26"}
        if function_name == "join_event"
        else None
    )

    result = client.request(method, path, json=body)

    assert result.status_code == status
    assert result.json()["code"] == error.code


@pytest.mark.parametrize(
    "method,path,body,module,function_name,response,status",
    SUCCESS_CASES,
)
def test_unmodified_stubs_return_501(
    method,
    path,
    body,
    module,
    function_name,
    response,
    status,
) -> None:
    override_current_user()

    result = client.request(method, path, json=body)

    assert result.status_code == 501
    assert result.json() == {
        "detail": "Not implemented yet",
        "code": "NOT_IMPLEMENTED",
    }


def _request_with_dev_header(user_id: str) -> Request:
    return Request({
        "type": "http",
        "method": "GET",
        "path": "/",
        "headers": [(b"x-dev-user-id", user_id.encode())],
        "query_string": b"",
        "server": ("test", 80),
        "client": ("test", 123),
        "scheme": "http",
    })


def test_local_dev_auth_header_works() -> None:
    settings = Settings(environment="local", allow_dev_auth=True)

    current_user = get_current_user(_request_with_dev_header("test-user"), settings)

    assert current_user.user_id == "test-user"


def test_whitespace_dev_auth_header_is_treated_as_missing() -> None:
    settings = Settings(environment="local", allow_dev_auth=True)

    with pytest.raises(AuthenticationError) as exc:
        get_current_user(_request_with_dev_header("   "), settings)

    assert exc.value.code == "UNAUTHORIZED"


@pytest.mark.parametrize("environment", ["dev", "prod"])
def test_dev_auth_header_is_ignored_outside_local(environment, caplog) -> None:
    settings = Settings(environment=environment, allow_dev_auth=True)

    with pytest.raises(AuthenticationError) as exc:
        get_current_user(_request_with_dev_header("test-user"), settings)

    assert exc.value.code == "UNAUTHORIZED"
    assert "ignored outside" in caplog.text


def test_rest_api_cognito_claims_are_read_from_api_gateway_event() -> None:
    request = Request({
        "type": "http",
        "method": "GET",
        "path": "/",
        "headers": [],
        "query_string": b"",
        "server": ("test", 80),
        "client": ("test", 123),
        "scheme": "http",
        "aws.event": {
            "requestContext": {
                "authorizer": {
                    "claims": {
                        "sub": "cognito-user",
                        "email": "alex@example.com",
                        "name": "Alex Noel",
                    },
                },
            },
        },
    })

    current_user = get_current_user(
        request,
        Settings(environment="prod", allow_dev_auth=False),
    )

    assert current_user.user_id == "cognito-user"
    assert current_user.email == "alex@example.com"
    assert current_user.name == "Alex Noel"


def test_http_api_jwt_claims_are_also_supported() -> None:
    request = Request({
        "type": "http",
        "method": "GET",
        "path": "/",
        "headers": [],
        "query_string": b"",
        "server": ("test", 80),
        "client": ("test", 123),
        "scheme": "http",
        "aws.event": {
            "requestContext": {
                "authorizer": {
                    "jwt": {
                        "claims": {
                            "sub": "cognito-user",
                            "email": "alex@example.com",
                            "name": "Alex Noel",
                        },
                    },
                },
            },
        },
    })

    current_user = get_current_user(
        request,
        Settings(environment="prod", allow_dev_auth=False),
    )

    assert current_user.user_id == "cognito-user"
    assert current_user.email == "alex@example.com"
    assert current_user.name == "Alex Noel"


def test_openapi_lists_all_protected_contract_paths() -> None:
    openapi = client.get("/openapi.json").json()
    paths = openapi["paths"]

    for _, path, *_ in SUCCESS_CASES:
        template_path = (
            path
            .replace("cabin", "{event_id}")
            .replace("item-1", "{wishlist_item_id}")
            .replace("user-2", "{participant_id}")
            .replace("notification-1", "{notification_id}")
        )
        assert template_path in paths


def test_openapi_methods_match_contract() -> None:
    openapi = client.get("/openapi.json").json()

    for method, path, *_ in SUCCESS_CASES:
        template_path = (
            path
            .replace("cabin", "{event_id}")
            .replace("item-1", "{wishlist_item_id}")
            .replace("user-2", "{participant_id}")
            .replace("notification-1", "{notification_id}")
        )
        assert method.lower() in openapi["paths"][template_path]
