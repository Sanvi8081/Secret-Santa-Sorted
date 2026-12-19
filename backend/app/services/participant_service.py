from datetime import datetime, timezone

from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.db.client import decode_last_key, dynamodb_error, encode_last_key, get_app_table
from app.schemas.participant import (
    ParticipantListResponse,
    ParticipantResponse,
    ParticipantRole,
)
from boto3.dynamodb.types import TypeSerializer
from botocore.exceptions import ClientError


def _event_key(event_id: str) -> dict:
    return {"PK": f"EVENT#{event_id}", "SK": "METADATA"}


def list_participants(
    user_id: str,
    event_id: str,
    limit: int,
    next_token: str | None,
) -> ParticipantListResponse:
    table = get_app_table()
    event = table.get_item(
        Key=_event_key(event_id),
        ConsistentRead=True,
    ).get("Item")
    if not event:
        raise NotFoundError("Event not found")
    if event.get("deleting"):
        raise ConflictError("Event deletion is in progress")
    current = table.get_item(
        Key={"PK": f"EVENT#{event_id}", "SK": f"PARTICIPANT#{user_id}"},
        ConsistentRead=True,
    ).get("Item")
    if not current:
        raise ForbiddenError("You are not a participant in this event")

    kwargs = {
        "Limit": limit,
        "ScanIndexForward": True,
    }
    context = f"participants:event={event_id}:user={user_id}:limit={limit}"
    start = decode_last_key(next_token, context)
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
    items = [
        ParticipantResponse(
            participant_id=item["user_id"],
            name=item["name"],
            email=item["email"],
            role=ParticipantRole.host if item["role"] == "host" else ParticipantRole.participant,
            is_current_user=item["user_id"] == user_id,
            joined_at=item["joined_at"],
        )
        for item in response.get("Items", [])
    ]
    return ParticipantListResponse(
        items=items,
        next_token=encode_last_key(response.get("LastEvaluatedKey"), context),
    )


def remove_participant(
    user_id: str,
    event_id: str,
    participant_id: str,
) -> None:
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
        raise ForbiddenError("Only the host can remove participants")
    participant = table.get_item(
        Key={"PK": f"EVENT#{event_id}", "SK": f"PARTICIPANT#{participant_id}"},
        ConsistentRead=True,
    ).get("Item")
    if not participant:
        raise NotFoundError("Participant not found")
    if participant_id == user_id:
        raise ConflictError("The host cannot be removed")
    if event.get("drawn"):
        raise ConflictError("Participants cannot be removed after the draw")
    if event.get("deleting"):
        raise ConflictError("Event deletion is in progress")
    serializer = TypeSerializer()
    version = int(event.get("membership_version", 0))
    now = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    try:
        table.meta.client.transact_write_items(
            TransactItems=[
                {
                    "Delete": {
                        "TableName": table.name,
                        "Key": {
                            "PK": serializer.serialize(f"EVENT#{event_id}"),
                            "SK": serializer.serialize(f"PARTICIPANT#{participant_id}"),
                        },
                        "ConditionExpression": "attribute_exists(PK)",
                    }
                },
                {
                    "Update": {
                        "TableName": table.name,
                        "Key": {
                            "PK": serializer.serialize(f"EVENT#{event_id}"),
                            "SK": serializer.serialize("METADATA"),
                        },
                        "UpdateExpression": "SET participant_count = participant_count - :one, membership_version = if_not_exists(membership_version, :zero) + :one, updated_at = :now",
                        "ExpressionAttributeValues": {
                            ":one": serializer.serialize(1),
                            ":zero": serializer.serialize(0),
                            ":now": serializer.serialize(now),
                            ":false": serializer.serialize(False),
                            ":version": serializer.serialize(version),
                        },
                        "ConditionExpression": "(drawn = :false OR attribute_not_exists(drawn)) AND attribute_not_exists(deleting) AND (membership_version = :version OR attribute_not_exists(membership_version))",
                    }
                },
            ]
        )
    except ClientError as exc:
        raise dynamodb_error(exc, "Participant removal")
