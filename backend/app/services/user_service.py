from datetime import datetime, timezone

from boto3.dynamodb.conditions import Attr
from botocore.exceptions import ClientError

from app.core.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.db.client import dynamodb_error, get_users_table
from app.schemas.user import SettingsResponse, SettingsUpdate, UserResponse, UserUpdate


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _defaults(user_id: str, name: str | None = None, email: str | None = None) -> dict:
    now = _utc_now().isoformat().replace("+00:00", "Z")
    return {
        "PK": f"USER#{user_id}",
        "SK": "PROFILE",
        "user_id": user_id,
        "name": (name or "").strip() or f"User-{user_id[:8]}",
        "email": (email or "").strip(),
        "description": None,
        "exchange_reminders": True,
        "invitation_updates": True,
        "wishlist_updates": True,
        "created_at": now,
        "updated_at": now,
    }


def _get_or_create(user_id: str, name: str | None = None, email: str | None = None) -> dict:
    table = get_users_table()
    key = {"PK": f"USER#{user_id}", "SK": "PROFILE"}
    try:
        existing = table.get_item(Key=key, ConsistentRead=True).get("Item")
    except ClientError as exc:
        raise dynamodb_error(exc, "Profile lookup")
    if existing:
        return existing
    item = _defaults(user_id, name, email)
    try:
        table.put_item(Item=item, ConditionExpression=Attr("PK").not_exists())
    except ClientError as exc:
        if exc.response.get("Error", {}).get("Code") == "ConditionalCheckFailedException":
            try:
                existing = table.get_item(Key=key, ConsistentRead=True).get("Item")
                if existing:
                    return existing
            except ClientError as lookup_exc:
                raise dynamodb_error(lookup_exc, "Profile lookup")
            raise dynamodb_error(exc, "Profile creation")
        raise dynamodb_error(exc, "Profile creation")
    return item


def _to_user(item: dict) -> UserResponse:
    return UserResponse(
        user_id=item["user_id"],
        name=item["name"],
        email=item["email"],
        description=item.get("description"),
        created_at=item["created_at"],
        updated_at=item["updated_at"],
    )


def get_user(
    user_id: str,
    name: str | None = None,
    email: str | None = None,
) -> UserResponse:
    """Return the profile, provisioning it once from Cognito claims when absent."""
    item = _get_or_create(user_id, name, email)
    return _to_user(item)


def update_user(
    user_id: str,
    update: UserUpdate,
    name: str | None = None,
    email: str | None = None,
) -> UserResponse:
    values = update.model_dump(exclude_unset=True)
    if "name" in values and values["name"] is None:
        raise BusinessRuleError("Profile name cannot be null")
    item = _get_or_create(user_id, name, email)
    if not values:
        return _to_user(item)
    expression_names = {}
    expression_values = {}
    set_parts = []
    for index, key in enumerate(("name", "email", "description"), start=1):
        if key not in values:
            continue
        expression_names[f"#k{index}"] = key
        expression_values[f":v{index}"] = values[key]
        set_parts.append(f"#k{index} = :v{index}")
    if not set_parts:
        return _to_user(item)
    expression_names["#updated"] = "updated_at"
    expression_values[":updated"] = _utc_now().isoformat().replace("+00:00", "Z")
    set_parts.append("#updated = :updated")
    try:
        get_users_table().update_item(
            Key={"PK": f"USER#{user_id}", "SK": "PROFILE"},
            UpdateExpression="SET " + ", ".join(set_parts),
            ExpressionAttributeNames=expression_names,
            ExpressionAttributeValues=expression_values,
            ConditionExpression=Attr("PK").exists(),
        )
    except ClientError as exc:
        raise dynamodb_error(exc, "Profile update")
    updated = get_users_table().get_item(
        Key={"PK": f"USER#{user_id}", "SK": "PROFILE"},
        ConsistentRead=True,
    ).get("Item") or item
    return _to_user(updated)


def get_settings(user_id: str) -> SettingsResponse:
    item = _get_or_create(user_id)
    return SettingsResponse(
        exchange_reminders=bool(item.get("exchange_reminders", True)),
        invitation_updates=bool(item.get("invitation_updates", True)),
        wishlist_updates=bool(item.get("wishlist_updates", True)),
    )


def update_settings(user_id: str, update: SettingsUpdate) -> SettingsResponse:
    values = update.model_dump(exclude_unset=True)
    if any(value is None for value in values.values()):
        raise BusinessRuleError("Notification settings cannot be null")
    item = _get_or_create(user_id)
    if not values:
        return get_settings(user_id)
    expression_names = {}
    expression_values = {}
    set_parts = []
    for index, key in enumerate(
        ("exchange_reminders", "invitation_updates", "wishlist_updates"),
        start=1,
    ):
        if key not in values:
            continue
        expression_names[f"#k{index}"] = key
        expression_values[f":v{index}"] = values[key]
        set_parts.append(f"#k{index} = :v{index}")
    expression_names["#updated"] = "updated_at"
    expression_values[":updated"] = _utc_now().isoformat().replace("+00:00", "Z")
    set_parts.append("#updated = :updated")
    try:
        get_users_table().update_item(
            Key={"PK": f"USER#{user_id}", "SK": "PROFILE"},
            UpdateExpression="SET " + ", ".join(set_parts),
            ExpressionAttributeNames=expression_names,
            ExpressionAttributeValues=expression_values,
            ConditionExpression=Attr("PK").exists(),
        )
    except ClientError as exc:
        raise dynamodb_error(exc, "Settings update")
    updated = get_users_table().get_item(
        Key={"PK": f"USER#{user_id}", "SK": "PROFILE"},
        ConsistentRead=True,
    ).get("Item") or item
    return SettingsResponse(
        exchange_reminders=bool(updated.get("exchange_reminders", True)),
        invitation_updates=bool(updated.get("invitation_updates", True)),
        wishlist_updates=bool(updated.get("wishlist_updates", True)),
    )
