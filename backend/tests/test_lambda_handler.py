import json

import pytest
from mangum import Mangum

from app.schemas.event import EventResponse
from app.services import event_service
from lambda_handler import handler


def api_gateway_v2_event(
    method: str,
    path: str,
    *,
    body: dict | None = None,
    claims: dict | None = None,
) -> dict:
    request_context = {
        "accountId": "123456789012",
        "apiId": "example",
        "domainName": "example.execute-api.ap-south-1.amazonaws.com",
        "domainPrefix": "example",
        "http": {
            "method": method,
            "path": path,
            "protocol": "HTTP/1.1",
            "sourceIp": "127.0.0.1",
            "userAgent": "test",
        },
        "requestId": "request-id",
        "routeKey": f"{method} {path}",
        "stage": "$default",
        "time": "19/Dec/2026:21:31:35 +0000",
        "timeEpoch": 1790000000000,
    }
    if claims is not None:
        request_context["authorizer"] = {"jwt": {"claims": claims}}

    return {
        "version": "2.0",
        "routeKey": f"{method} {path}",
        "rawPath": path,
        "rawQueryString": "",
        "headers": {
            "host": "example.execute-api.ap-south-1.amazonaws.com",
            "user-agent": "test",
            "x-forwarded-proto": "https",
            "x-forwarded-port": "443",
            "content-type": "application/json",
        },
        "requestContext": request_context,
        "body": json.dumps(body) if body is not None else None,
        "isBase64Encoded": False,
    }


def test_lambda_handler_serves_health_endpoint() -> None:
    response = handler(api_gateway_v2_event("GET", "/health"), None)

    assert isinstance(handler, Mangum)
    assert response["statusCode"] == 200
    assert json.loads(response["body"])["status"] == "ok"


def test_lambda_handler_serves_rest_api_v1_health_event() -> None:
    event = {
        "resource": "/health",
        "path": "/health",
        "httpMethod": "GET",
        "headers": {
            "Host": "example.execute-api.ap-south-1.amazonaws.com",
            "X-Forwarded-Proto": "https",
        },
        "multiValueHeaders": None,
        "queryStringParameters": None,
        "multiValueQueryStringParameters": None,
        "pathParameters": None,
        "stageVariables": None,
        "requestContext": {
            "resourceId": "resource-id",
            "resourcePath": "/health",
            "httpMethod": "GET",
            "requestTime": "19/Dec/2026:21:31:35 +0000",
            "requestTimeEpoch": 1790000000000,
            "requestId": "request-id",
            "path": "/health",
            "accountId": "123456789012",
            "protocol": "HTTP/1.1",
            "stage": "prod",
            "domainName": "example.execute-api.ap-south-1.amazonaws.com",
            "apiId": "example",
        },
        "body": None,
        "isBase64Encoded": False,
    }

    response = handler(event, None)

    assert response["statusCode"] == 200
    assert json.loads(response["body"])["status"] == "ok"


def test_lambda_handler_returns_json_404_for_invalid_route() -> None:
    response = handler(api_gateway_v2_event("GET", "/does-not-exist"), None)

    assert response["statusCode"] == 404
    assert json.loads(response["body"]) == {"detail": "Not Found"}


def test_lambda_handler_returns_json_401_without_cognito_claims() -> None:
    response = handler(api_gateway_v2_event("GET", "/api/v1/me"), None)

    assert response["statusCode"] == 401
    assert json.loads(response["body"]) == {
        "detail": "Authentication is required",
        "code": "UNAUTHORIZED",
    }


def test_lambda_handler_handles_json_request(monkeypatch: pytest.MonkeyPatch) -> None:
    expected = EventResponse(
        event_id="cabin",
        name="Christmas at the Cabin",
        description="Our annual cozy cabin exchange.",
        event_date="2027-01-10T18:00:00Z",
        budget=35.0,
        participant_count=5,
        status="names_drawn",
        role="hosting",
        drawn=True,
        invite_code="CABIN25",
        created_at="2026-12-01T12:00:00Z",
        updated_at="2026-12-10T12:00:00Z",
    )
    monkeypatch.setattr(
        event_service,
        "create_event",
        lambda *args, **kwargs: expected,
    )

    response = handler(
        api_gateway_v2_event(
            "POST",
            "/api/v1/events",
            body={
                "name": "Christmas at the Cabin",
                "description": "Our annual cozy cabin exchange.",
                "event_date": "2027-01-10T18:00:00Z",
                "budget": 35.0,
            },
            claims={
                "sub": "cognito-user",
                "email": "alex@example.com",
                "name": "Alex Noel",
            },
        ),
        None,
    )

    assert response["statusCode"] == 201
    assert json.loads(response["body"]) == expected.model_dump(mode="json")
