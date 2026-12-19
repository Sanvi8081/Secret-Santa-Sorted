
import base64
import binascii
import json
import hmac
import hashlib
import math
import re
import time
from decimal import Decimal, InvalidOperation
from typing import Any
from functools import lru_cache

import boto3
from botocore.exceptions import ClientError

from app.config import get_settings
from app.core.exceptions import (
    BusinessRuleError,
    ConflictError,
    NotFoundError,
)


@lru_cache
def get_dynamodb_resource():
    settings = get_settings()
    return boto3.resource(
        "dynamodb",
        region_name=settings.aws_region,
    )


def get_users_table():
    settings = get_settings()
    return get_dynamodb_resource().Table(settings.users_table_name)


def get_app_table():
    settings = get_settings()
    return get_dynamodb_resource().Table(settings.app_table_name)


def get_table():
    """Primary application table used by all Secret Santa entities."""
    return get_app_table()


def _b64url_encode(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode("ascii").rstrip("=")


def _b64url_decode(value: str) -> bytes:
    if not value or not re.fullmatch(r"[A-Za-z0-9_-]+", value):
        raise ValueError("Invalid Base64URL encoding")
    padding = "=" * (-len(value) % 4)
    try:
        return base64.b64decode(
            (value + padding).encode("ascii"),
            altchars=b"-_",
            validate=True,
        )
    except (binascii.Error, UnicodeEncodeError) as exc:
        raise ValueError("Invalid Base64URL encoding") from exc


def encode_last_key(
    key: dict[str, Any] | None,
    context: str,
) -> str | None:
    if not key:
        return None

    if not isinstance(context, str) or not context.strip():
        raise BusinessRuleError("Invalid pagination context")

    if not isinstance(key, dict) or not key:
        raise BusinessRuleError("Invalid pagination token")

    def encode_value(value: Any) -> dict[str, Any]:
        if isinstance(value, Decimal):
            if not value.is_finite():
                raise BusinessRuleError("Invalid pagination token")
            return {"$decimal": str(value)}
        if isinstance(value, bytes):
            return {"$bytes": base64.b64encode(value).decode("ascii")}
        if isinstance(value, str):
            return {"$string": value}
        if isinstance(value, bool):
            return {"$bool": value}
        if isinstance(value, int):
            return {"$int": str(value)}
        if isinstance(value, float):
            if not math.isfinite(value):
                raise BusinessRuleError("Invalid pagination token")
            return {"$float": repr(value)}
        raise BusinessRuleError("Invalid pagination token")

    try:
        encoded_key = {}
        for name, value in key.items():
            if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9]*", name):
                raise BusinessRuleError("Invalid pagination token")
            encoded_key[name] = encode_value(value)
        settings = get_settings()
        envelope = {
            "context": context,
            "expires_at": int(time.time()) + max(1, settings.pagination_token_ttl_seconds),
            "key": encoded_key,
        }
        payload_segment = _b64url_encode(
            json.dumps(envelope, separators=(",", ":"), sort_keys=True).encode("utf-8")
        )
        signature = hmac.new(
            settings.pagination_secret.encode("utf-8"),
            payload_segment.encode("ascii"),
            hashlib.sha256,
        ).digest()
        return f"{payload_segment}.{_b64url_encode(signature)}"
    except (TypeError, ValueError):
        raise BusinessRuleError("Invalid pagination token")


def decode_last_key(
    token: str | None,
    context: str,
) -> dict[str, Any] | None:
    if not isinstance(context, str) or not context.strip():
        raise BusinessRuleError("Invalid pagination context")
    if token is None:
        return None
    if not isinstance(token, str) or not token:
        raise BusinessRuleError("Invalid pagination token")
    try:
        if token.count(".") != 1:
            raise ValueError("Malformed pagination token")
        payload_segment, signature_segment = token.split(".", 1)
        payload_bytes = _b64url_decode(payload_segment)
        signature = _b64url_decode(signature_segment)
        settings = get_settings()
        expected = hmac.new(
            settings.pagination_secret.encode("utf-8"),
            payload_segment.encode("ascii"),
            hashlib.sha256,
        ).digest()
        if not hmac.compare_digest(signature, expected):
            raise ValueError("Invalid pagination token signature")
        envelope = json.loads(payload_bytes.decode("utf-8"))
        if not isinstance(envelope, dict):
            raise ValueError("Malformed pagination envelope")
        if envelope.get("context") != context:
            raise ValueError("Pagination token context mismatch")
        expires_at = envelope.get("expires_at")
        if not isinstance(expires_at, int) or isinstance(expires_at, bool):
            raise ValueError("Malformed pagination expiration")
        if expires_at < int(time.time()):
            raise ValueError("Expired pagination token")
        encoded = envelope.get("key")
        if not isinstance(encoded, dict) or not encoded:
            raise ValueError("Pagination key must be an object")

        def decode_value(value: Any) -> Any:
            if not isinstance(value, dict) or len(value) != 1:
                raise ValueError("Malformed pagination key")
            kind, raw = next(iter(value.items()))
            if kind == "$string":
                return raw if isinstance(raw, str) else (_ for _ in ()).throw(ValueError())
            if kind == "$decimal":
                if not isinstance(raw, str) or not raw:
                    raise ValueError("Malformed decimal")
                try:
                    decimal_value = Decimal(raw)
                except InvalidOperation as exc:
                    raise ValueError("Malformed decimal") from exc
                if not decimal_value.is_finite():
                    raise ValueError("Malformed decimal")
                return decimal_value
            if kind == "$bytes":
                if not isinstance(raw, str):
                    raise ValueError("Malformed bytes")
                try:
                    return base64.b64decode(raw, validate=True)
                except binascii.Error as exc:
                    raise ValueError("Malformed bytes") from exc
            if kind == "$bool":
                return raw if isinstance(raw, bool) else (_ for _ in ()).throw(ValueError())
            if kind == "$int":
                if not isinstance(raw, str) or not re.fullmatch(r"-?(0|[1-9][0-9]*)", raw):
                    raise ValueError("Malformed integer")
                return int(raw)
            if kind == "$float":
                if not isinstance(raw, str):
                    raise ValueError("Malformed float")
                float_value = float(raw)
                if not math.isfinite(float_value):
                    raise ValueError("Malformed float")
                return float_value
            raise ValueError("Unknown pagination key type")

        decoded = {}
        for name, value in encoded.items():
            if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9]*", name):
                raise ValueError("Malformed pagination key name")
            decoded[name] = decode_value(value)
        if not decoded:
            raise ValueError("Empty pagination key")
        return decoded
    except (ValueError, UnicodeDecodeError, json.JSONDecodeError, TypeError, binascii.Error, OverflowError):
        raise BusinessRuleError("Invalid pagination token")


def dynamodb_error(exc: Exception, operation: str) -> Exception:
    """Translate AWS DynamoDB failures to stable domain exceptions."""
    code = ""
    if isinstance(exc, ClientError):
        code = exc.response.get("Error", {}).get("Code", "")
    if code in {"ConditionalCheckFailedException", "TransactionCanceledException"}:
        if code == "ConditionalCheckFailedException" or any(
            isinstance(reason, dict)
            and reason.get("Code") == "ConditionalCheckFailed"
            for reason in exc.response.get("CancellationReasons", [])
        ):
            return ConflictError(f"{operation} could not be completed due to a concurrent change")
        if code == "TransactionCanceledException":
            return BusinessRuleError(f"{operation} was rejected by the database")
    if code == "ResourceNotFoundException":
        return NotFoundError("Required database resource was not found")
    if code == "ProvisionedThroughputExceededException":
        return ConflictError("The database is temporarily busy")
    if code == "ValidationException":
        return BusinessRuleError("The database rejected the operation")
    return Exception("An unexpected database error occurred")
