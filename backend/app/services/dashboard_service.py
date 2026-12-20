from datetime import datetime, timezone

from app.core.exceptions import NotFoundError
from app.db.client import get_app_table, get_users_table
from app.schemas.dashboard import DashboardSummaryResponse, JourneyStep
from app.schemas.event import EventResponse, EventRole, EventStatus
from app.schemas.notification import NotificationResponse, NotificationType
from app.schemas.wishlist import WishlistItemResponse
from app.services import user_service


def _parse_iso(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def get_dashboard_summary(user_id: str) -> DashboardSummaryResponse:
    user_service.get_user(user_id)
    app_table = get_app_table()
    profile = get_users_table().get_item(
        Key={"PK": f"USER#{user_id}", "SK": "PROFILE"},
        ConsistentRead=True,
    ).get("Item")
    if not profile:
        raise NotFoundError("Profile not found")

    memberships = []
    start = None
    while True:
        kwargs = {"ScanIndexForward": False}
        if start:
            kwargs["ExclusiveStartKey"] = start
        response = app_table.query(
            IndexName="GSI3",
            KeyConditionExpression="GSI3PK = :user",
            ExpressionAttributeValues={":user": f"USER#{user_id}"},
            **kwargs,
        )
        memberships.extend(response.get("Items", []))
        start = response.get("LastEvaluatedKey")
        if not start:
            break
    event_items = []
    for membership in memberships:
        event = app_table.get_item(
            Key={
                "PK": f"EVENT#{membership['event_id']}",
                "SK": "METADATA",
            },
            ConsistentRead=True,
        ).get("Item")
        if event and not event.get("deleting"):
            event_items.append(event)

    exchanges = []
    future_events = []
    draw_complete_count = 0
    now = datetime.now(timezone.utc)
    sorted_events = sorted(
        event_items,
        key=lambda value: value["event_date"],
        reverse=True,
    )
    for event in sorted_events:
        drawn = bool(event.get("drawn", False))
        if drawn:
            draw_complete_count += 1
        member = app_table.get_item(
            Key={
                "PK": f"EVENT#{event['event_id']}",
                "SK": f"PARTICIPANT#{user_id}",
            },
            ConsistentRead=True,
        ).get("Item")
        role = EventRole.hosting if member and member.get("role") == "host" else EventRole.attending
        exchanges.append(EventResponse(
            event_id=event["event_id"],
            name=event["name"],
            description=event.get("description", ""),
            event_date=event["event_date"],
            budget=float(event["budget"]),
            participant_count=int(event.get("participant_count", 0)),
            status=EventStatus.names_drawn if drawn else EventStatus.waiting_for_draw,
            role=role,
            drawn=drawn,
            invite_code=event.get("invite_code") if role == EventRole.hosting else None,
            created_at=event["created_at"],
            updated_at=event["updated_at"],
        ))
        try:
            event_date = _parse_iso(event["event_date"])
            if event_date >= now:
                future_events.append(event)
        except (TypeError, ValueError):
            pass

    wishlist = []
    start = None
    while True:
        kwargs = {}
        if start:
            kwargs["ExclusiveStartKey"] = start
        response = app_table.query(
            KeyConditionExpression="PK = :pk AND begins_with(SK, :prefix)",
            ExpressionAttributeValues={
                ":pk": f"USER#{user_id}",
                ":prefix": "WISHLIST#",
            },
            **kwargs,
        )
        wishlist.extend(response.get("Items", []))
        start = response.get("LastEvaluatedKey")
        if not start:
            break

    latest_notification = None
    latest_notification_response = app_table.query(
        IndexName="GSI5",
        KeyConditionExpression="GSI5PK = :user",
        ExpressionAttributeValues={":user": f"USER#{user_id}"},
        ScanIndexForward=False,
        Limit=1,
    )
    notifications = latest_notification_response.get("Items", [])
    if notifications:
        item = notifications[0]
        latest_notification = NotificationResponse(
            notification_id=item["notification_id"],
            type=NotificationType(item["type"]),
            title=item["title"],
            message=item["message"],
            event_id=item.get("event_id"),
            read=bool(item.get("read", False)),
            created_at=item["created_at"],
        )

    future_events.sort(
        key=lambda value: value["event_date"],
    )
    suitable_events = []
    for event in future_events:
        if event.get("deleting"):
            continue
        if event.get("drawn"):
            assignment = app_table.get_item(
                Key={
                    "PK": f"EVENT#{event['event_id']}",
                    "SK": f"ASSIGNMENT#{user_id}",
                },
                ConsistentRead=True,
            ).get("Item")
            if assignment and assignment.get("revealed"):
                continue
        suitable_events.append(event)
    current_event = (
        suitable_events[0]
        if suitable_events
        else (future_events[0] if future_events else (sorted_events[0] if sorted_events else None))
    )
    days_until = 0
    if current_event:
        try:
            delta = _parse_iso(current_event["event_date"]) - now
            days_until = max(0, delta.days)
        except (TypeError, ValueError):
            days_until = 0

    journey = JourneyStep.join
    if current_event:
        if not current_event.get("drawn"):
            journey = JourneyStep.wishlist if not wishlist else JourneyStep.draw
        else:
            assignment = app_table.get_item(
                Key={
                    "PK": f"EVENT#{current_event['event_id']}",
                    "SK": f"ASSIGNMENT#{user_id}",
                },
                ConsistentRead=True,
            ).get("Item")
            if assignment and assignment.get("revealed"):
                journey = JourneyStep.gift
            elif assignment:
                journey = JourneyStep.reveal
    elif not wishlist:
        journey = JourneyStep.join

    wishlist_peek = [
        WishlistItemResponse(
            wishlist_item_id=item["wishlist_item_id"],
            title=item["title"],
            description=item.get("description", ""),
            price=float(item["price"]),
            tag=item["tag"],
            image=item.get("image", ""),
            created_at=item["created_at"],
            updated_at=item["updated_at"],
        )
        for item in sorted(wishlist, key=lambda value: value["created_at"], reverse=True)[:3]
    ]
    display_name = profile["name"].split()[0] if profile.get("name") else "Friend"
    return DashboardSummaryResponse(
        user_name=display_name,
        days_until_next_exchange=days_until,
        journey_step=journey,
        current_event_id=current_event["event_id"] if current_event else None,
        exchange_count=len(event_items),
        draw_complete_count=draw_complete_count,
        wishlist_count=len(wishlist),
        exchanges=exchanges,
        latest_notification=latest_notification,
        wishlist_peek=wishlist_peek,
    )
