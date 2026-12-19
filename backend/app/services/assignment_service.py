import random
import logging
from datetime import datetime, timezone

from boto3.dynamodb.types import TypeSerializer
from botocore.exceptions import ClientError

from app.core.exceptions import (
    BusinessRuleError,
    ConflictError,
    ForbiddenError,
    NotFoundError,
)
from app.db.client import dynamodb_error, get_app_table, get_users_table
from app.schemas.assignment import AssignmentResponse, DrawResponse, SecretSantaResponse
from app.services import notification_service

logger = logging.getLogger(__name__)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _event_key(event_id: str) -> dict:
    return {"PK": f"EVENT#{event_id}", "SK": "METADATA"}


def _derangement(user_ids: list[str]) -> dict[str, str]:
    if len(user_ids) < 2:
        raise BusinessRuleError("At least two participants are required")
    ids = user_ids[:]
    for _ in range(100):
        shuffled = ids[:]
        random.shuffle(shuffled)
        if all(giver != recipient for giver, recipient in zip(ids, shuffled)):
            return dict(zip(ids, shuffled))
    raise BusinessRuleError("Could not create a valid Secret Santa draw")


def _participants(event_id: str) -> list[dict]:
    table = get_app_table()
    participants = []
    start = None
    while True:
        kwargs = {"ConsistentRead": True}
        if start:
            kwargs["ExclusiveStartKey"] = start
        response = table.query(
            KeyConditionExpression="PK = :pk AND begins_with(SK, :prefix)",
            ExpressionAttributeValues={
                ":pk": f"EVENT#{event_id}",
                ":prefix": "PARTICIPANT#",
            },
            **kwargs,
        )
        participants.extend(response.get("Items", []))
        start = response.get("LastEvaluatedKey")
        if not start:
            break
    return participants


def _profile_name(user_id: str) -> str:
    item = get_users_table().get_item(
        Key={"PK": f"USER#{user_id}", "SK": "PROFILE"},
        ConsistentRead=True,
    ).get("Item")
    return item["name"] if item else f"User-{user_id[:8]}"


def draw_names(user_id: str, event_id: str) -> DrawResponse:
    table = get_app_table()
    event = table.get_item(
        Key=_event_key(event_id),
        ConsistentRead=True,
    ).get("Item")
    if not event:
        raise NotFoundError("Event not found")
    host = table.get_item(
        Key={"PK": f"EVENT#{event_id}", "SK": f"PARTICIPANT#{user_id}"},
        ConsistentRead=True,
    ).get("Item")
    if not host or host.get("role") != "host":
        raise ForbiddenError("Only the host can draw names")
    if event.get("drawn"):
        raise ConflictError("Names have already been drawn")
    if event.get("deleting"):
        raise ConflictError("A deletion is in progress")
    participants = _participants(event_id)
    if len(participants) > 99:
        raise BusinessRuleError("Too many participants for a transactional draw")
    mapping = _derangement([item["user_id"] for item in participants])
    now = _now()
    assignment_items = []
    for giver_id, recipient_id in mapping.items():
        assignment_items.append({
            "PK": f"EVENT#{event_id}",
            "SK": f"ASSIGNMENT#{giver_id}",
            "entity_type": "ASSIGNMENT",
            "event_id": event_id,
            "giver_user_id": giver_id,
            "matched_user_id": recipient_id,
            "revealed": False,
            "revealed_at": None,
            "created_at": now,
            "GSI4PK": f"RECIPIENT#{recipient_id}",
            "GSI4SK": f"EVENT#{event_id}",
        })
    serializer = TypeSerializer()
    try:
        serialized_items = [
            {
                "Put": {
                    "TableName": table.name,
                    "Item": {key: serializer.serialize(value) for key, value in item.items()},
                    "ConditionExpression": "attribute_not_exists(SK)",
                }
            }
            for item in assignment_items
        ]
        table.meta.client.transact_write_items(
            TransactItems=[
                *serialized_items,
                {
                    "Update": {
                        "TableName": table.name,
                        "Key": {
                            key: serializer.serialize(value)
                            for key, value in _event_key(event_id).items()
                        },
                        "UpdateExpression": "SET drawn = :drawn, status = :status, drawn_at = :now, updated_at = :now",
                        "ExpressionAttributeValues": {
                            ":drawn": serializer.serialize(True),
                            ":status": serializer.serialize("names_drawn"),
                            ":now": serializer.serialize(now),
                            ":false": serializer.serialize(False),
                            ":version": serializer.serialize(int(event.get("membership_version", 0))),
                        },
                        "ConditionExpression": "(attribute_not_exists(drawn) OR drawn = :false) AND attribute_not_exists(deleting) AND (attribute_not_exists(membership_version) OR membership_version = :version)",
                    }
                },
            ]
        )
    except ClientError as exc:
        raise dynamodb_error(exc, "Name draw")
    for participant in participants:
        try:
            notification_service.create_notification(
                participant["user_id"],
                "assignment_ready",
                "Your match is ready!",
                "The names have been drawn.",
                event_id,
            )
        except Exception:
            logger.exception("Notification creation failed after committed draw")
    return DrawResponse(
        event_id=event_id,
        drawn_at=now,
        participant_count=len(participants),
    )


def get_assignment(user_id: str, event_id: str) -> AssignmentResponse:
    table = get_app_table()
    event = table.get_item(
        Key=_event_key(event_id),
        ConsistentRead=True,
    ).get("Item")
    if not event:
        raise NotFoundError("Event not found")
    membership = table.get_item(
        Key={"PK": f"EVENT#{event_id}", "SK": f"PARTICIPANT#{user_id}"},
        ConsistentRead=True,
    ).get("Item")
    if not membership:
        raise ForbiddenError("You are not a participant in this event")
    if not event.get("drawn"):
        raise BusinessRuleError("Names have not been drawn yet")
    assignment = table.get_item(
        Key={"PK": f"EVENT#{event_id}", "SK": f"ASSIGNMENT#{user_id}"},
        ConsistentRead=True,
    ).get("Item")
    if not assignment:
        raise NotFoundError("Assignment not found")
    matched_id = assignment["matched_user_id"]
    return AssignmentResponse(
        event_id=event_id,
        matched_user_id=matched_id,
        matched_user_name=_profile_name(matched_id),
        budget=float(event["budget"]),
        revealed=bool(assignment.get("revealed", False)),
        revealed_at=assignment.get("revealed_at"),
    )


def reveal_assignment(user_id: str, event_id: str) -> AssignmentResponse:
    table = get_app_table()
    event = table.get_item(
        Key=_event_key(event_id),
        ConsistentRead=True,
    ).get("Item")
    if not event:
        raise NotFoundError("Event not found")
    membership = table.get_item(
        Key={"PK": f"EVENT#{event_id}", "SK": f"PARTICIPANT#{user_id}"},
        ConsistentRead=True,
    ).get("Item")
    if not membership:
        raise ForbiddenError("You are not a participant in this event")
    if not event.get("drawn"):
        raise BusinessRuleError("Names have not been drawn yet")
    key = {"PK": f"EVENT#{event_id}", "SK": f"ASSIGNMENT#{user_id}"}
    assignment = table.get_item(Key=key, ConsistentRead=True).get("Item")
    if not assignment:
        raise NotFoundError("Assignment not found")
    if assignment.get("revealed"):
        return get_assignment(user_id, event_id)
    now = _now()
    try:
        table.update_item(
            Key=key,
            UpdateExpression="SET revealed = :true, revealed_at = :now",
            ExpressionAttributeValues={":true": True, ":now": now},
            ConditionExpression="attribute_exists(PK)",
        )
    except ClientError as exc:
        raise dynamodb_error(exc, "Assignment reveal")
    assignment["revealed"] = True
    assignment["revealed_at"] = now
    return AssignmentResponse(
        event_id=event_id,
        matched_user_id=assignment["matched_user_id"],
        matched_user_name=_profile_name(assignment["matched_user_id"]),
        budget=float(event["budget"]),
        revealed=True,
        revealed_at=now,
    )


def get_secret_santa(user_id: str, event_id: str) -> SecretSantaResponse:
    table = get_app_table()
    event = table.get_item(
        Key=_event_key(event_id),
        ConsistentRead=True,
    ).get("Item")
    if not event:
        raise NotFoundError("Event not found")
    membership = table.get_item(
        Key={"PK": f"EVENT#{event_id}", "SK": f"PARTICIPANT#{user_id}"},
        ConsistentRead=True,
    ).get("Item")
    if not membership:
        raise ForbiddenError("You are not a participant in this event")
    if not event.get("drawn"):
        raise BusinessRuleError("Names have not been drawn yet")
    response = table.query(
        IndexName="GSI4",
        KeyConditionExpression="GSI4PK = :recipient AND GSI4SK = :event_key",
        ExpressionAttributeValues={
            ":recipient": f"RECIPIENT#{user_id}",
            ":event_key": f"EVENT#{event_id}",
        },
        Limit=1,
    )
    item = next(iter(response.get("Items", [])), None)
    if not item:
        start = None
        while item is None:
            kwargs = {"ConsistentRead": True}
            if start:
                kwargs["ExclusiveStartKey"] = start
            fallback = table.query(
                KeyConditionExpression="PK = :pk AND begins_with(SK, :prefix)",
                ExpressionAttributeValues={
                    ":pk": f"EVENT#{event_id}",
                    ":prefix": "ASSIGNMENT#",
                },
                **kwargs,
            )
            item = next(
                (
                    candidate for candidate in fallback.get("Items", [])
                    if candidate.get("matched_user_id") == user_id
                ),
                None,
            )
            start = fallback.get("LastEvaluatedKey")
            if not start:
                break
    if not item:
        raise BusinessRuleError("Secret Santa assignment is not available yet")
    if not item.get("revealed"):
        raise BusinessRuleError("Your Secret Santa has not been revealed yet")
    return SecretSantaResponse(
        event_id=event_id,
        secret_santa_name=_profile_name(item["giver_user_id"]),
        revealed=True,
        revealed_at=item.get("revealed_at"),
    )
