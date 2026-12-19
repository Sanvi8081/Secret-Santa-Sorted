import secrets
import string
from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

from boto3.dynamodb.types import TypeSerializer
from botocore.exceptions import ClientError

from app.core.exceptions import (
    BusinessRuleError,
    ConflictError,
    ForbiddenError,
    NotFoundError,
)
from app.db.client import (
    decode_last_key,
    dynamodb_error,
    encode_last_key,
    get_app_table,
    get_users_table,
)
from app.schemas.event import (
    EventCreate,
    EventListResponse,
    EventRole,
    EventScope,
    EventStatus,
    EventUpdate,
    EventResponse,
)

MAX_EVENT_PARTICIPANTS = 99


def _now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _event_date_text(value: datetime) -> str:
    if value.tzinfo is None or value.utcoffset() is None:
        raise BusinessRuleError("event_date must include a valid UTC offset")
    return value.astimezone(timezone.utc).isoformat(
        timespec="microseconds"
    ).replace("+00:00", "Z")


def _event_key(event_id: str) -> dict:
    return {"PK": f"EVENT#{event_id}", "SK": "METADATA"}


def _participant_key(event_id: str, user_id: str) -> dict:
    return {"PK": f"EVENT#{event_id}", "SK": f"PARTICIPANT#{user_id}"}


def _profile_name(user_id: str) -> str:
    item = get_users_table().get_item(
        Key={"PK": f"USER#{user_id}", "SK": "PROFILE"},
        ConsistentRead=True,
    ).get("Item")
    return item["name"] if item else f"User-{user_id[:8]}"


def _profile_email(user_id: str) -> str:
    item = get_users_table().get_item(
        Key={"PK": f"USER#{user_id}", "SK": "PROFILE"},
        ConsistentRead=True,
    ).get("Item")
    return item["email"] if item else ""


def _generate_invite_code() -> str:
    alphabet = string.ascii_uppercase + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(8))


def _to_event(item: dict, user_id: str) -> EventResponse:
    table = get_app_table()
    membership = table.get_item(
        Key=_participant_key(item["event_id"], user_id),
        ConsistentRead=True,
    ).get("Item")
    role = (
        EventRole.hosting
        if membership and membership.get("role") == "host"
        else EventRole.attending
        if membership
        else EventRole.attending
    )
    invite_code = item.get("invite_code") if role == EventRole.hosting else None
    return EventResponse(
        event_id=item["event_id"],
        name=item["name"],
        description=item.get("description") or "",
        event_date=item["event_date"],
        budget=float(item["budget"]),
        participant_count=int(item.get("participant_count", 0)),
        status=EventStatus.names_drawn if item.get("drawn") else EventStatus.waiting_for_draw,
        role=role,
        drawn=bool(item.get("drawn", False)),
        invite_code=invite_code,
        created_at=item["created_at"],
        updated_at=item["updated_at"],
    )


def _get_event_item(event_id: str) -> dict:
    item = get_app_table().get_item(
        Key=_event_key(event_id),
        ConsistentRead=True,
    ).get("Item")
    if not item:
        raise NotFoundError("Event not found")
    return item


def _get_membership(event_id: str, user_id: str) -> dict | None:
    return get_app_table().get_item(
        Key=_participant_key(event_id, user_id),
        ConsistentRead=True,
    ).get("Item")


def _require_membership(event_id: str, user_id: str) -> dict:
    membership = _get_membership(event_id, user_id)
    if not membership:
        raise ForbiddenError("You are not a participant in this event")
    return membership


def _require_host(event_id: str, user_id: str) -> dict:
    membership = _require_membership(event_id, user_id)
    if membership.get("role") != "host":
        raise ForbiddenError("Only the host can perform this action")
    return membership


def list_events(
    user_id: str,
    scope: EventScope,
    role: EventRole | None,
    status: EventStatus | None,
    limit: int,
    next_token: str | None,
) -> EventListResponse:
    table = get_app_table()
    role_context = role.value if role else "all"
    status_context = status.value if status else "all"
    context = (
        f"events:discover:user={user_id}:role={role_context}:status={status_context}:limit={limit}"
        if scope == EventScope.discover
        else f"events:memberships:user={user_id}:role={role_context}:status={status_context}:limit={limit}"
    )
    exclusive_start = decode_last_key(next_token, context)
    if scope == EventScope.discover:
        items = []
        last_key = exclusive_start
        while len(items) < limit:
            kwargs = {"Limit": 1, "ScanIndexForward": False}
            if last_key:
                kwargs["ExclusiveStartKey"] = last_key
            response = table.query(
                IndexName="GSI2",
                KeyConditionExpression="GSI2PK = :public",
                ExpressionAttributeValues={":public": "DISCOVERABLE"},
                **kwargs,
            )
            last_key = response.get("LastEvaluatedKey")
            for candidate in response.get("Items", []):
                event = table.get_item(
                    Key=_event_key(candidate["event_id"]),
                    ConsistentRead=True,
                ).get("Item")
                if not event:
                    continue
                if event.get("deleting") or event.get("drawn"):
                    continue
                if not event.get("public", True):
                    continue
                if _get_membership(event["event_id"], user_id):
                    continue
                items.append(_to_event(event, user_id))
                if len(items) >= limit:
                    break
            if not last_key:
                break
        return EventListResponse(
            items=items,
            next_token=encode_last_key(last_key, context) if len(items) == limit and last_key else None,
        )

    items = []
    last_key = exclusive_start
    seen = set()
    while len(items) < limit:
        kwargs = {"Limit": 1, "ScanIndexForward": False}
        if last_key:
            kwargs["ExclusiveStartKey"] = last_key
        response = table.query(
            IndexName="GSI3",
            KeyConditionExpression="GSI3PK = :user",
            ExpressionAttributeValues={":user": f"USER#{user_id}"},
            **kwargs,
        )
        last_key = response.get("LastEvaluatedKey")
        for membership in response.get("Items", []):
            event_id = membership.get("event_id")
            if not event_id or event_id in seen:
                continue
            seen.add(event_id)
            event = table.get_item(
                Key=_event_key(event_id),
                ConsistentRead=True,
            ).get("Item")
            if not event or event.get("deleting"):
                continue
            current_membership = _get_membership(event_id, user_id)
            if not current_membership:
                continue
            if status is not None:
                drawn = bool(event.get("drawn", False))
                if status == EventStatus.names_drawn and not drawn:
                    continue
                if status == EventStatus.waiting_for_draw and drawn:
                    continue
            member_role = current_membership.get("role")
            if role is not None:
                if role == EventRole.hosting and member_role != "host":
                    continue
                if role == EventRole.attending and member_role == "host":
                    continue
            items.append(_to_event(event, user_id))
            if len(items) >= limit:
                break
        if not last_key:
            break
    return EventListResponse(
        items=items,
        next_token=encode_last_key(last_key, context) if len(items) == limit and last_key else None,
    )


def create_event(user_id: str, request: EventCreate) -> EventResponse:
    table = get_app_table()
    serializer = TypeSerializer()

    for attempt in range(5):
        event_id = str(uuid4())
        now = _now()
        invite_code = _generate_invite_code()
        existing = table.query(
            IndexName="GSI1",
            KeyConditionExpression="GSI1PK = :invite",
            ExpressionAttributeValues={":invite": f"INVITE#{invite_code}"},
            Limit=1,
        ).get("Items", [])
        if existing:
            continue

        event_date = _event_date_text(request.event_date)
        item = {
            "PK": f"EVENT#{event_id}",
            "SK": "METADATA",
            "entity_type": "EVENT",
            "event_id": event_id,
            "name": request.name.strip(),
            "description": request.description.strip(),
            "event_date": event_date,
            "budget": Decimal(str(request.budget)),
            "participant_count": 1,
            "membership_version": 1,
            "status": "waiting_for_draw",
            "drawn": False,
            "invite_code": invite_code,
            "public": True,
            "GSI1PK": f"INVITE#{invite_code}",
            "GSI1SK": f"EVENT#{event_id}",
            "GSI2PK": "DISCOVERABLE",
            "GSI2SK": f"{event_date}#{event_id}",
            "created_at": now,
            "updated_at": now,
        }
        membership = {
            "PK": f"EVENT#{event_id}",
            "SK": f"PARTICIPANT#{user_id}",
            "entity_type": "PARTICIPANT",
            "event_id": event_id,
            "user_id": user_id,
            "name": _profile_name(user_id),
            "email": _profile_email(user_id),
            "role": "host",
            "joined_at": now,
            "GSI3PK": f"USER#{user_id}",
            "GSI3SK": f"PARTICIPANT#{event_id}",
        }
        invite_reservation = {
            "PK": f"INVITE#{invite_code}",
            "SK": "RESERVATION",
            "entity_type": "INVITE_RESERVATION",
            "invite_code": invite_code,
            "event_id": event_id,
            "created_at": now,
        }

        try:
            table.meta.client.transact_write_items(
                TransactItems=[
                    {
                        "Put": {
                            "TableName": table.name,
                            "Item": {
                                key: serializer.serialize(value)
                                for key, value in item.items()
                            },
                            "ConditionExpression": "attribute_not_exists(PK)",
                        }
                    },
                    {
                        "Put": {
                            "TableName": table.name,
                            "Item": {
                                key: serializer.serialize(value)
                                for key, value in membership.items()
                            },
                            "ConditionExpression": "attribute_not_exists(SK)",
                        }
                    },
                    {
                        "Put": {
                            "TableName": table.name,
                            "Item": {
                                key: serializer.serialize(value)
                                for key, value in invite_reservation.items()
                            },
                            "ConditionExpression": "attribute_not_exists(PK)",
                        }
                    },
                ]
            )
        except ClientError as exc:
            code = exc.response.get("Error", {}).get("Code")
            reasons = exc.response.get("CancellationReasons", [])
            reservation_collided = (
                code == "TransactionCanceledException"
                and len(reasons) > 2
                and isinstance(reasons[2], dict)
                and reasons[2].get("Code") == "ConditionalCheckFailed"
            )
            if reservation_collided and attempt < 4:
                continue
            raise dynamodb_error(exc, "Event creation")

        return _to_event(item, user_id)

    raise ConflictError("Could not generate a unique invite code")


def get_event(user_id: str, event_id: str) -> EventResponse:
    item = _get_event_item(event_id)
    _require_membership(event_id, user_id)
    return _to_event(item, user_id)


def update_event(user_id: str, event_id: str, request: EventUpdate) -> EventResponse:
    item = _get_event_item(event_id)
    _require_host(event_id, user_id)
    if item.get("deleting"):
        raise ConflictError("Event deletion is in progress")
    if item.get("drawn"):
        raise ConflictError("Event details cannot be changed after the draw")
    values = request.model_dump(exclude_unset=True)
    if any(key in values and values[key] is None for key in ("name", "event_date", "budget")):
        raise BusinessRuleError("Event name, date, and budget cannot be null")
    if not values:
        return _to_event(item, user_id)
    expression_names = {}
    expression_values = {}
    event_date_text = None
    for index, (key, value) in enumerate(values.items(), start=1):
        if key == "event_date":
            try:
                value = _event_date_text(value)
            except (AttributeError, ValueError, OverflowError, BusinessRuleError):
                raise BusinessRuleError("event_date must include a valid UTC offset")
            event_date_text = value
        if key == "budget" and value is not None:
            value = Decimal(str(value))
        expression_names[f"#k{index}"] = key
        expression_values[f":v{index}"] = value
    set_parts = [
        f"#k{i} = :v{i}"
        for i in range(1, len(values) + 1)
        if f"#k{i}" in expression_names
    ]
    if event_date_text is not None:
        expression_names["#gsi2sk"] = "GSI2SK"
        expression_values[":gsi2sk"] = f"{event_date_text}#{event_id}"
        set_parts.append("#gsi2sk = :gsi2sk")
    expression_names["#updated"] = "updated_at"
    expression_values[":updated"] = _now()
    set_parts.append("#updated = :updated")
    expression_names["#drawn"] = "drawn"
    expression_names["#version"] = "membership_version"
    expression_values[":false"] = False
    expression_values[":version"] = int(item.get("membership_version", 0))
    try:
        get_app_table().update_item(
            Key=_event_key(event_id),
            UpdateExpression="SET " + ", ".join(set_parts),
            ExpressionAttributeNames=expression_names,
            ExpressionAttributeValues=expression_values,
            ConditionExpression="attribute_exists(PK) AND attribute_not_exists(deleting) AND (#drawn = :false OR attribute_not_exists(#drawn)) AND (attribute_not_exists(#version) OR #version = :version)",
        )
    except ClientError as exc:
        raise dynamodb_error(exc, "Event update")
    updated = get_app_table().get_item(
        Key=_event_key(event_id),
        ConsistentRead=True,
    ).get("Item")
    return _to_event(updated or item, user_id)


def delete_event(user_id: str, event_id: str) -> None:
    table = get_app_table()
    item = _get_event_item(event_id)
    _require_host(event_id, user_id)
    if item.get("drawn"):
        raise ConflictError("A drawn event cannot be deleted")
    if item.get("deleting"):
        raise ConflictError("Event deletion is already in progress")

    serializer = TypeSerializer()
    now = _now()
    try:
        table.meta.client.transact_write_items(
            TransactItems=[
                {
                    "Update": {
                        "TableName": table.name,
                        "Key": {
                            key: serializer.serialize(value)
                            for key, value in _event_key(event_id).items()
                        },
                        "UpdateExpression": "SET deleting = :true, deleted_at = :now, updated_at = :now",
                        "ExpressionAttributeValues": {
                            ":true": serializer.serialize(True),
                            ":now": serializer.serialize(now),
                            ":false": serializer.serialize(False),
                        },
                        "ConditionExpression": "(drawn = :false OR attribute_not_exists(drawn)) AND attribute_not_exists(deleting)",
                    }
                }
            ]
        )
    except ClientError as exc:
        raise dynamodb_error(exc, "Event deletion")

    start = None
    while True:
        kwargs = {}
        if start:
            kwargs["ExclusiveStartKey"] = start
        response = table.query(
            KeyConditionExpression="PK = :pk",
            ExpressionAttributeValues={":pk": f"EVENT#{event_id}"},
            **kwargs,
        )
        records = [
            record for record in response.get("Items", [])
            if record["SK"] != "METADATA"
        ]
        for offset in range(0, len(records), 99):
            chunk = records[offset:offset + 99]
            try:
                table.meta.client.transact_write_items(
                    TransactItems=[
                        {
                            "Delete": {
                                "TableName": table.name,
                                "Key": {
                                    "PK": serializer.serialize(record["PK"]),
                                    "SK": serializer.serialize(record["SK"]),
                                },
                            }
                        }
                        for record in chunk
                    ]
                )
            except ClientError as exc:
                raise dynamodb_error(exc, "Event deletion")
        start = response.get("LastEvaluatedKey")
        if not start:
            break
    try:
        table.delete_item(
            Key=_event_key(event_id),
            ConditionExpression="deleting = :true",
            ExpressionAttributeValues={":true": True},
        )
        invite_code = item.get("invite_code")
        if invite_code:
            table.delete_item(
                Key={"PK": f"INVITE#{invite_code}", "SK": "RESERVATION"}
            )
    except ClientError as exc:
        raise dynamodb_error(exc, "Event deletion")


def join_event(user_id: str, invite_code: str) -> EventResponse:
    table = get_app_table()
    code = invite_code.strip().upper()
    result = table.query(
        IndexName="GSI1",
        KeyConditionExpression="GSI1PK = :invite",
        ExpressionAttributeValues={":invite": f"INVITE#{code}"},
        Limit=1,
    )
    items = result.get("Items", [])
    if not items:
        raise NotFoundError("Invite code not found")
    event_id = items[0]["event_id"]
    item = _get_event_item(event_id)
    if item.get("deleting"):
        raise ConflictError("Event deletion is in progress")
    if item.get("drawn"):
        raise ConflictError("Names have already been drawn")
    if _get_membership(event_id, user_id):
        raise ConflictError("You have already joined this event")
    if int(item.get("participant_count", 0)) >= MAX_EVENT_PARTICIPANTS:
        raise ConflictError("Event has reached its participant limit")
    now = _now()
    membership = {
        "PK": f"EVENT#{event_id}",
        "SK": f"PARTICIPANT#{user_id}",
        "entity_type": "PARTICIPANT",
        "event_id": event_id,
        "user_id": user_id,
        "name": _profile_name(user_id),
        "email": _profile_email(user_id),
        "role": "participant",
        "joined_at": now,
        "GSI3PK": f"USER#{user_id}",
        "GSI3SK": f"PARTICIPANT#{event_id}",
    }
    serializer = TypeSerializer()
    version = int(item.get("membership_version", 0))
    try:
        table.meta.client.transact_write_items(
            TransactItems=[
                {
                    "Put": {
                        "TableName": table.name,
                        "Item": {
                            key: serializer.serialize(value)
                            for key, value in membership.items()
                        },
                        "ConditionExpression": "attribute_not_exists(SK)",
                    }
                },
                {
                    "Update": {
                        "TableName": table.name,
                        "Key": {
                            key: serializer.serialize(value)
                            for key, value in _event_key(event_id).items()
                        },
                        "UpdateExpression": "SET participant_count = participant_count + :one, membership_version = if_not_exists(membership_version, :zero) + :one, updated_at = :now",
                        "ExpressionAttributeValues": {
                            ":one": serializer.serialize(1),
                            ":zero": serializer.serialize(0),
                            ":now": serializer.serialize(now),
                            ":false": serializer.serialize(False),
                            ":version": serializer.serialize(version),
                            ":max_participants": serializer.serialize(MAX_EVENT_PARTICIPANTS),
                        },
                        "ConditionExpression": "(drawn = :false OR attribute_not_exists(drawn)) AND attribute_not_exists(deleting) AND participant_count < :max_participants AND (membership_version = :version OR attribute_not_exists(membership_version))",
                    }
                },
            ]
        )
    except ClientError as exc:
        raise dynamodb_error(exc, "Join event")
    updated = table.get_item(
        Key=_event_key(event_id),
        ConsistentRead=True,
    ).get("Item") or item
    return _to_event(updated, user_id)


def leave_event(user_id: str, event_id: str) -> None:
    table = get_app_table()
    item = _get_event_item(event_id)
    if item.get("deleting"):
        raise ConflictError("Event deletion is in progress")
    membership = _require_membership(event_id, user_id)
    if membership.get("role") == "host":
        raise ForbiddenError("The host cannot leave the event")
    if item.get("drawn"):
        raise ConflictError("Participants cannot leave after the draw")
    serializer = TypeSerializer()
    version = int(item.get("membership_version", 0))
    try:
        table.meta.client.transact_write_items(
            TransactItems=[
                {
                    "Delete": {
                        "TableName": table.name,
                        "Key": {
                            key: serializer.serialize(value)
                            for key, value in _participant_key(event_id, user_id).items()
                        },
                        "ConditionExpression": "attribute_exists(PK)",
                    }
                },
                {
                    "Update": {
                        "TableName": table.name,
                        "Key": {
                            key: serializer.serialize(value)
                            for key, value in _event_key(event_id).items()
                        },
                        "UpdateExpression": "SET participant_count = participant_count - :one, membership_version = if_not_exists(membership_version, :zero) + :one, updated_at = :now",
                        "ExpressionAttributeValues": {
                            ":one": serializer.serialize(1),
                            ":zero": serializer.serialize(0),
                            ":now": serializer.serialize(_now()),
                            ":false": serializer.serialize(False),
                            ":version": serializer.serialize(version),
                        },
                        "ConditionExpression": "(drawn = :false OR attribute_not_exists(drawn)) AND attribute_not_exists(deleting) AND (membership_version = :version OR attribute_not_exists(membership_version))",
                    }
                },
            ]
        )
    except ClientError as exc:
        raise dynamodb_error(exc, "Leave event")
