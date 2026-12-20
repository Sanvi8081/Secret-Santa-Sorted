from datetime import datetime, timezone
from uuid import uuid4

from botocore.exceptions import ClientError

from app.core.exceptions import ForbiddenError, NotFoundError
from app.db.client import (
    decode_last_key,
    dynamodb_error,
    encode_last_key,
    get_app_table,
)
from app.schemas.notification import (
    NotificationListResponse,
    NotificationResponse,
    NotificationType,
    UnreadCountResponse,
)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


def _key(user_id: str, notification_id: str) -> dict:
    return {"PK": f"USER#{user_id}", "SK": f"NOTIFICATION#{notification_id}"}


def _to_notification(item: dict) -> NotificationResponse:
    return NotificationResponse(
        notification_id=item["notification_id"],
        type=NotificationType(item["type"]),
        title=item["title"],
        message=item["message"],
        event_id=item.get("event_id"),
        read=bool(item.get("read", False)),
        created_at=item["created_at"],
    )


def list_notifications(
    user_id: str,
    limit: int,
    next_token: str | None,
) -> NotificationListResponse:
    context = f"notifications:user={user_id}:limit={limit}"
    start = decode_last_key(next_token, context)
    table = get_app_table()
    kwargs = {"IndexName": "GSI5", "ScanIndexForward": False, "Limit": limit}
    if start:
        kwargs["ExclusiveStartKey"] = start
    try:
        response = table.query(
            KeyConditionExpression="GSI5PK = :user",
            ExpressionAttributeValues={":user": f"USER#{user_id}"},
            **kwargs,
        )
    except ClientError as exc:
        raise dynamodb_error(exc, "Notification listing")
    return NotificationListResponse(
        items=[_to_notification(item) for item in response.get("Items", [])],
        next_token=encode_last_key(response.get("LastEvaluatedKey"), context),
    )


def get_unread_count(user_id: str) -> UnreadCountResponse:
    table = get_app_table()
    unread = 0
    start = None
    while True:
        kwargs = {}
        if start:
            kwargs["ExclusiveStartKey"] = start
        try:
            response = table.query(
                KeyConditionExpression="PK = :pk AND begins_with(SK, :prefix)",
                FilterExpression="#read = :false",
                ExpressionAttributeNames={
                    "#read": "read",
                },
                ExpressionAttributeValues={
                    ":pk": f"USER#{user_id}",
                    ":prefix": "NOTIFICATION#",
                    ":false": False,
                },
                Select="COUNT",
                **kwargs,
            )
        except ClientError as exc:
            raise dynamodb_error(exc, "Notification count")
        unread += int(response.get("Count", 0))
        start = response.get("LastEvaluatedKey")
        if not start:
            break
    return UnreadCountResponse(unread_count=unread)


def mark_notification_read(
    user_id: str,
    notification_id: str,
) -> None:
    table = get_app_table()
    try:
        item = table.get_item(
            Key=_key(user_id, notification_id),
            ConsistentRead=True,
        ).get("Item")
    except ClientError as exc:
        raise dynamodb_error(exc, "Notification lookup")
    if not item:
        raise NotFoundError("Notification not found")
    key = {"PK": item["PK"], "SK": item["SK"]}
    try:
        table.update_item(
            Key=key,
            UpdateExpression="SET #read = :true",
            ExpressionAttributeNames={"#read": "read"},
            ExpressionAttributeValues={":true": True, ":notification": notification_id},
            ConditionExpression="attribute_exists(PK) AND notification_id = :notification",
        )
    except ClientError as exc:
        raise dynamodb_error(exc, "Notification update")


def mark_all_read(user_id: str) -> None:
    table = get_app_table()
    start = None
    while True:
        kwargs = {}
        if start:
            kwargs["ExclusiveStartKey"] = start
        try:
            response = table.query(
                KeyConditionExpression="PK = :pk AND begins_with(SK, :prefix)",
                ExpressionAttributeValues={
                    ":pk": f"USER#{user_id}",
                    ":prefix": "NOTIFICATION#",
                },
                **kwargs,
            )
        except ClientError as exc:
            raise dynamodb_error(exc, "Notification listing")
        for item in response.get("Items", []):
            if not item.get("read"):
                try:
                    table.update_item(
                        Key={"PK": item["PK"], "SK": item["SK"]},
                        UpdateExpression="SET #read = :true",
                        ExpressionAttributeNames={"#read": "read"},
                        ExpressionAttributeValues={
                            ":true": True,
                            ":notification": item["notification_id"],
                        },
                        ConditionExpression="attribute_exists(PK) AND notification_id = :notification",
                    )
                except ClientError as exc:
                    if exc.response.get("Error", {}).get("Code") == "ConditionalCheckFailedException":
                        continue
                    raise dynamodb_error(exc, "Notification update")
        start = response.get("LastEvaluatedKey")
        if not start:
            break


def create_notification(
    user_id: str,
    notification_type: str,
    title: str,
    message: str,
    event_id: str | None = None,
) -> NotificationResponse:
    now = _now()
    notification_id = str(uuid4())
    timeline_key = f"{now}#{notification_id}"
    item = {
        "PK": f"USER#{user_id}",
        "SK": f"NOTIFICATION#{notification_id}",
        "notification_id": notification_id,
        "entity_type": "NOTIFICATION",
        "type": notification_type,
        "title": title,
        "message": message,
        "event_id": event_id,
        "read": False,
        "created_at": now,
        "GSI5PK": f"USER#{user_id}",
        "GSI5SK": timeline_key,
    }
    try:
        get_app_table().put_item(Item=item)
    except ClientError as exc:
        raise dynamodb_error(exc, "Notification creation")
    return _to_notification(item)
