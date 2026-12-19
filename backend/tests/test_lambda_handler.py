import json

from mangum import Mangum

from lambda_handler import handler


def test_lambda_handler_serves_health_endpoint() -> None:
    event = {
        "version": "2.0",
        "routeKey": "GET /health",
        "rawPath": "/health",
        "rawQueryString": "",
        "headers": {
            "host": "example.execute-api.us-east-1.amazonaws.com",
            "user-agent": "test",
            "x-forwarded-proto": "https",
            "x-forwarded-port": "443",
        },
        "requestContext": {
            "accountId": "123456789012",
            "apiId": "example",
            "domainName": "example.execute-api.us-east-1.amazonaws.com",
            "domainPrefix": "example",
            "http": {
                "method": "GET",
                "path": "/health",
                "protocol": "HTTP/1.1",
                "sourceIp": "127.0.0.1",
                "userAgent": "test",
            },
            "requestId": "request-id",
            "routeKey": "GET /health",
            "stage": "$default",
            "time": "19/Dec/2026:21:31:35 +0000",
            "timeEpoch": 1790000000000,
        },
        "isBase64Encoded": False,
    }

    response = handler(event, None)

    assert isinstance(handler, Mangum)
    assert response["statusCode"] == 200
    assert json.loads(response["body"])["status"] == "ok"
