from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

from boto3.dynamodb.conditions import Attr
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
from app.schemas.wishlist import (
    MatchedWishlistResponse,
    WishlistCreate,
    WishlistItemResponse,
    WishlistListResponse,
    WishlistUpdate,
)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _item_key(user_id: str, item_id: str) -> dict:
    return {"PK": f"USER#{user_id}", "SK": f"WISHLIST#{item_id}"}


def _to_item(item: dict) -> WishlistItemResponse:
    return WishlistItemResponse(
        wishlist_item_id=item["wishlist_item_id"],
        title=item["title"],
        description=item.get("description") or "",
        price=float(item["price"]),
        tag=item["tag"],
        image=item.get("image", ""),
        created_at=item["created_at"],
        updated_at=item["updated_at"],
    )


def list_my_wishlist(
    user_id: str,
    limit: int,
    next_token: str | None,
) -> WishlistListResponse:
    table = get_app_table()
    kwargs = {"Limit": limit, "ScanIndexForward": True}
    context = f"wishlist:user={user_id}:limit={limit}"
    start = decode_last_key(next_token, context)
    if start:
        kwargs["ExclusiveStartKey"] = start
    response = table.query(
        KeyConditionExpression="PK = :pk AND begins_with(SK, :prefix)",
        ExpressionAttributeValues={
            ":pk": f"USER#{user_id}",
            ":prefix": "WISHLIST#",
        },
        ConsistentRead=True,
        **kwargs,
    )
    return WishlistListResponse(
        items=[_to_item(item) for item in response.get("Items", [])],
        next_token=encode_last_key(response.get("LastEvaluatedKey"), context),
    )


def create_wishlist_item(
    user_id: str,
    request: WishlistCreate,
) -> WishlistItemResponse:
    item_id = str(uuid4())
    now = _now()
    item = {
        "PK": f"USER#{user_id}",
        "SK": f"WISHLIST#{item_id}",
        "entity_type": "WISHLIST",
        "wishlist_item_id": item_id,
        "user_id": user_id,
        "title": request.title.strip(),
        "description": request.description.strip(),
        "price": Decimal(str(request.price)),
        "tag": request.tag.value,
        "image": request.image,
        "created_at": now,
        "updated_at": now,
    }
    try:
        get_app_table().put_item(
            Item=item,
            ConditionExpression=Attr("SK").not_exists(),
        )
    except ClientError as exc:
        raise dynamodb_error(exc, "Wishlist item creation")
    return _to_item(item)


def update_wishlist_item(
    user_id: str,
    wishlist_item_id: str,
    request: WishlistUpdate,
) -> WishlistItemResponse:
    table = get_app_table()
    key = _item_key(user_id, wishlist_item_id)
    item = table.get_item(Key=key, ConsistentRead=True).get("Item")
    if not item:
        raise NotFoundError("Wishlist item not found")
    if item["user_id"] != user_id:
        raise ForbiddenError("You cannot update another user's wishlist")
    values = request.model_dump(exclude_unset=True)
    if any(
        key in values and values[key] is None
        for key in ("title", "price", "tag", "image")
    ):
        raise BusinessRuleError("Wishlist title, price, tag, and image cannot be null")
    if not values:
        return _to_item(item)
    expression_names = {}
    expression_values = {}
    set_parts = []
    for index, (key_name, value) in enumerate(values.items(), start=1):
        if key_name == "tag":
            value = value.value
        if key_name == "price":
            value = Decimal(str(value))
        if key_name in ("title", "description") and isinstance(value, str):
            value = value.strip()
        expression_names[f"#k{index}"] = key_name
        expression_values[f":v{index}"] = value
        set_parts.append(f"#k{index} = :v{index}")
    expression_names["#updated"] = "updated_at"
    expression_values[":updated"] = _now()
    set_parts.append("#updated = :updated")
    expression_names["#owner"] = "user_id"
    expression_values[":owner"] = user_id
    try:
        table.update_item(
            Key=key,
            UpdateExpression="SET " + ", ".join(set_parts),
            ExpressionAttributeNames=expression_names,
            ExpressionAttributeValues=expression_values,
            ConditionExpression="attribute_exists(PK) AND #owner = :owner",
        )
    except ClientError as exc:
        raise dynamodb_error(exc, "Wishlist item update")
    updated = table.get_item(Key=key, ConsistentRead=True).get("Item") or item
    return _to_item(updated)


def delete_wishlist_item(
    user_id: str,
    wishlist_item_id: str,
) -> None:
    table = get_app_table()
    key = _item_key(user_id, wishlist_item_id)
    item = table.get_item(Key=key, ConsistentRead=True).get("Item")
    if not item:
        raise NotFoundError("Wishlist item not found")
    if item["user_id"] != user_id:
        raise ForbiddenError("You cannot delete another user's wishlist")
    try:
        table.delete_item(
            Key=key,
            ConditionExpression="attribute_exists(PK) AND user_id = :owner",
            ExpressionAttributeValues={":owner": user_id},
        )
    except ClientError as exc:
        raise dynamodb_error(exc, "Wishlist item deletion")


def get_matched_wishlist(
    user_id: str,
    event_id: str,
) -> MatchedWishlistResponse:
    table = get_app_table()
    event = table.get_item(
        Key={"PK": f"EVENT#{event_id}", "SK": "METADATA"},
        ConsistentRead=True,
    ).get("Item")
    if not event:
        raise NotFoundError("Event not found")
    if event.get("deleting"):
        raise ConflictError("Event deletion is in progress")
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
    matched_profile = get_users_table().get_item(
        Key={"PK": f"USER#{matched_id}", "SK": "PROFILE"},
        ConsistentRead=True,
    ).get("Item")
    matched_name = matched_profile["name"] if matched_profile else f"User-{matched_id[:8]}"
    wishlist_items = []
    start = None
    while True:
        kwargs = {}
        if start:
            kwargs["ExclusiveStartKey"] = start
        response = table.query(
            KeyConditionExpression="PK = :pk AND begins_with(SK, :prefix)",
            ExpressionAttributeValues={
                ":pk": f"USER#{matched_id}",
                ":prefix": "WISHLIST#",
            },
            ConsistentRead=True,
            **kwargs,
        )
        wishlist_items.extend(response.get("Items", []))
        start = response.get("LastEvaluatedKey")
        if not start:
            break
    return MatchedWishlistResponse(
        event_id=event_id,
        matched_user_name=matched_name,
        budget=float(event["budget"]),
        items=[_to_item(item) for item in wishlist_items],
    )
