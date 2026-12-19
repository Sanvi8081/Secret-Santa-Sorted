from datetime import datetime, timezone
from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.services import assignment_service, dashboard_service, event_service, user_service
from app.core.exceptions import BusinessRuleError, ConflictError
from app.schemas.event import EventCreate, EventUpdate
from app.db.client import decode_last_key, dynamodb_error, encode_last_key
from app.services import notification_service, participant_service, wishlist_service
from app.schemas.user import SettingsUpdate, UserUpdate
from app.schemas.wishlist import WishlistUpdate
from botocore.exceptions import ClientError


def test_secret_santa_draw_is_a_derangement() -> None:
    user_ids = [f"user-{index}" for index in range(20)]

    for _ in range(100):
        mapping = assignment_service._derangement(user_ids)
        assert set(mapping) == set(user_ids)
        assert set(mapping.values()) == set(user_ids)
        assert all(giver != recipient for giver, recipient in mapping.items())


def test_user_profile_is_not_overwritten_by_missing_claim(monkeypatch) -> None:
    item = {
        "PK": "USER#cognito-user",
        "SK": "PROFILE",
        "user_id": "cognito-user",
        "name": "Existing Name",
        "email": "existing@example.com",
        "description": "Existing description",
        "exchange_reminders": True,
        "invitation_updates": True,
        "wishlist_updates": True,
        "created_at": "2026-01-01T00:00:00Z",
        "updated_at": "2026-01-01T00:00:00Z",
    }

    class FakeUsersTable:
        def get_item(self, Key, **kwargs):
            assert kwargs.get("ConsistentRead") is True
            return {"Item": item}

    monkeypatch.setattr(user_service, "get_users_table", lambda: FakeUsersTable())

    profile = user_service.get_user("cognito-user")

    assert profile.name == "Existing Name"
    assert profile.email == "existing@example.com"


@pytest.mark.parametrize(
    ("model", "field"),
    [
        (EventUpdate, "name"),
        (EventUpdate, "event_date"),
        (EventUpdate, "budget"),
        (WishlistUpdate, "title"),
        (WishlistUpdate, "price"),
        (WishlistUpdate, "tag"),
        (WishlistUpdate, "image"),
        (UserUpdate, "name"),
        (SettingsUpdate, "exchange_reminders"),
        (SettingsUpdate, "invitation_updates"),
        (SettingsUpdate, "wishlist_updates"),
    ],
)
def test_required_update_fields_reject_explicit_null(model, field: str) -> None:
    with pytest.raises(ValidationError):
        model.model_validate({field: None})


def test_optional_description_updates_accept_null() -> None:
    assert EventUpdate.model_validate({"description": None}).description is None
    assert WishlistUpdate.model_validate({"description": None}).description is None
    assert UserUpdate.model_validate({"description": None}).description is None


def test_nullable_descriptions_are_normalized_to_response_strings(monkeypatch) -> None:
    class FakeTable:
        def get_item(self, Key, **kwargs):
            return {"Item": {"role": "participant"}}

    monkeypatch.setattr(event_service, "get_app_table", lambda: FakeTable())

    event = event_service._to_event(
        {
            "event_id": "e1",
            "name": "Cabin",
            "description": None,
            "event_date": "2027-01-01T00:00:00.000000Z",
            "budget": Decimal("25"),
            "participant_count": 1,
            "created_at": "2026-01-01T00:00:00Z",
            "updated_at": "2026-01-01T00:00:00Z",
        },
        "u1",
    )
    wishlist_item = wishlist_service._to_item(
        {
            "wishlist_item_id": "w1",
            "title": "Gift",
            "description": None,
            "price": Decimal("10"),
            "tag": "most_wanted",
            "image": "",
            "created_at": "2026-01-01T00:00:00Z",
            "updated_at": "2026-01-01T00:00:00Z",
        }
    )

    assert event.description == ""
    assert wishlist_item.description == ""


def test_event_date_gsi_format_is_fixed_width_and_lexically_ordered() -> None:
    whole_second = datetime(2027, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    fractional = datetime(2027, 1, 1, 12, 0, 0, 100000, tzinfo=timezone.utc)
    later_fractional = datetime(2027, 1, 1, 12, 0, 0, 900000, tzinfo=timezone.utc)

    values = [
        event_service._event_date_text(value)
        for value in (whole_second, fractional, later_fractional)
    ]

    assert values == [
        "2027-01-01T12:00:00.000000Z",
        "2027-01-01T12:00:00.100000Z",
        "2027-01-01T12:00:00.900000Z",
    ]
    assert values == sorted(values)


def test_event_update_uses_fixed_width_date_for_storage_and_gsi2(monkeypatch) -> None:
    new_event_date = datetime(2027, 1, 1, 12, 0, 0, 100000, tzinfo=timezone.utc)
    expected_date = "2027-01-01T12:00:00.100000Z"
    update_call = {}

    class FakeTable:
        updated = False

        def get_item(self, Key, **kwargs):
            if Key["SK"] == "METADATA":
                date_text = expected_date if self.updated else "2027-01-01T12:00:00.000000Z"
                return {
                    "Item": {
                        "event_id": "e1",
                        "name": "Cabin",
                        "description": "",
                        "event_date": date_text,
                        "budget": Decimal("25"),
                        "participant_count": 1,
                        "membership_version": 1,
                        "created_at": "2026-01-01T00:00:00Z",
                        "updated_at": "2026-01-01T00:00:00Z",
                    }
                }
            return {"Item": {"role": "host"}}

        def update_item(self, **kwargs):
            update_call.update(kwargs)
            self.updated = True

    monkeypatch.setattr(event_service, "get_app_table", lambda: FakeTable())

    event_service.update_event("host", "e1", EventUpdate(event_date=new_event_date))

    assert update_call["ExpressionAttributeValues"][":v1"] == expected_date
    assert update_call["ExpressionAttributeValues"][":gsi2sk"] == f"{expected_date}#e1"


def test_event_update_service_rejects_null_required_values(monkeypatch) -> None:
    class FakeTable:
        def get_item(self, Key, **kwargs):
            if Key["SK"] == "METADATA":
                return {"Item": {"event_id": "e1", "drawn": False}}
            return {"Item": {"role": "host"}}

    monkeypatch.setattr(event_service, "get_app_table", lambda: FakeTable())

    with pytest.raises(BusinessRuleError, match="cannot be null"):
        event_service.update_event(
            "host",
            "e1",
            EventUpdate.model_construct(name=None),
        )


def test_wishlist_update_service_rejects_null_required_values(monkeypatch) -> None:
    class FakeTable:
        def get_item(self, Key, **kwargs):
            return {"Item": {"user_id": "u1"}}

    monkeypatch.setattr(wishlist_service, "get_app_table", lambda: FakeTable())

    with pytest.raises(BusinessRuleError, match="cannot be null"):
        wishlist_service.update_wishlist_item(
            "u1",
            "w1",
            WishlistUpdate.model_construct(title=None),
        )


def test_profile_and_settings_services_reject_null_required_values(monkeypatch) -> None:
    def fail_if_accessed():
        raise AssertionError("Invalid updates must be rejected before database access")

    monkeypatch.setattr(user_service, "get_users_table", fail_if_accessed)

    with pytest.raises(BusinessRuleError, match="name cannot be null"):
        user_service.update_user("u1", UserUpdate.model_construct(name=None))
    with pytest.raises(BusinessRuleError, match="settings cannot be null"):
        user_service.update_settings(
            "u1",
            SettingsUpdate.model_construct(exchange_reminders=None),
        )


def test_profile_update_persists_email(monkeypatch) -> None:
    calls = []

    class FakeTable:
        item = {
            "user_id": "u1",
            "name": "Old Name",
            "email": "old@example.com",
            "description": None,
            "created_at": "2026-01-01T00:00:00Z",
            "updated_at": "2026-01-01T00:00:00Z",
        }

        def get_item(self, Key, **kwargs):
            return {"Item": self.item}

        def update_item(self, **kwargs):
            calls.append(kwargs)
            self.item["name"] = kwargs["ExpressionAttributeValues"][":v1"]
            self.item["email"] = kwargs["ExpressionAttributeValues"][":v2"]

    monkeypatch.setattr(user_service, "get_users_table", lambda: FakeTable())

    profile = user_service.update_user(
        "u1",
        UserUpdate(name="New Name", email="new@example.com"),
    )

    assert profile.email == "new@example.com"
    assert calls[0]["ExpressionAttributeValues"][":v2"] == "new@example.com"


def test_join_rejects_when_participant_limit_is_already_reached(monkeypatch) -> None:
    calls = []

    class FakeClient:
        def transact_write_items(self, **kwargs):
            calls.append(kwargs)

    class FakeTable:
        name = "SecretSantaData"
        meta = type("Meta", (), {"client": FakeClient()})()

        def query(self, **kwargs):
            return {"Items": [{"event_id": "e1"}]}

        def get_item(self, Key, **kwargs):
            if Key["SK"] == "METADATA":
                return {
                    "Item": {
                        "event_id": "e1",
                        "participant_count": 99,
                        "membership_version": 4,
                    }
                }
            return {"Item": None}

    monkeypatch.setattr(event_service, "get_app_table", lambda: FakeTable())

    with pytest.raises(ConflictError, match="participant limit"):
        event_service.join_event("u2", "MERRY26")

    assert calls == []


def test_join_limit_is_enforced_transactionally_for_concurrent_joins(monkeypatch) -> None:
    captured = []
    collision = ClientError(
        {
            "Error": {"Code": "TransactionCanceledException", "Message": "Transaction cancelled"},
            "CancellationReasons": [
                {"Code": "None"},
                {"Code": "ConditionalCheckFailed"},
            ],
        },
        "TransactWriteItems",
    )

    class FakeClient:
        def transact_write_items(self, **kwargs):
            captured.append(kwargs)
            raise collision

    class FakeTable:
        name = "SecretSantaData"
        meta = type("Meta", (), {"client": FakeClient()})()

        def query(self, **kwargs):
            return {"Items": [{"event_id": "e1"}]}

        def get_item(self, Key, **kwargs):
            if Key["SK"] == "METADATA":
                return {
                    "Item": {
                        "event_id": "e1",
                        "participant_count": 98,
                        "membership_version": 4,
                    }
                }
            return {"Item": None}

    class FakeUsersTable:
        def get_item(self, Key, **kwargs):
            return {"Item": {"name": "Guest", "email": "guest@example.com"}}

    monkeypatch.setattr(event_service, "get_app_table", lambda: FakeTable())
    monkeypatch.setattr(event_service, "get_users_table", lambda: FakeUsersTable())

    with pytest.raises(ConflictError):
        event_service.join_event("u2", "MERRY26")

    transaction = captured[0]["TransactItems"]
    event_update = transaction[1]["Update"]
    assert "participant_count < :max_participants" in event_update["ConditionExpression"]
    assert event_update["ExpressionAttributeValues"][":max_participants"] == {"N": "99"}

def test_pagination_cursor_round_trips_typed_key() -> None:
    original = {
        "PK": "EVENT#cabin",
        "SK": "PARTICIPANT#user-1",
        "sequence": 42,
    }

    context = "test:pagination"
    decoded = decode_last_key(
        encode_last_key(original, context),
        context,
    )

    assert decoded == original


def test_invalid_pagination_cursor_is_rejected() -> None:
    try:
        decode_last_key("not-a-valid-dynamodb-cursor", "test:pagination")
    except BusinessRuleError as exc:
        assert exc.code == "BUSINESS_RULE"
    else:
        raise AssertionError("Invalid cursor should be rejected")


def test_notification_uses_contract_key_shape(monkeypatch) -> None:
    captured = {}

    class FakeTable:
        def put_item(self, Item):
            captured.update(Item)

    monkeypatch.setattr(notification_service, "get_app_table", lambda: FakeTable())

    notification = notification_service.create_notification(
        "user-1",
        "assignment_ready",
        "Ready",
        "Names drawn",
        "event-1",
    )

    assert captured["PK"] == "USER#user-1"
    assert captured["SK"].startswith("NOTIFICATION#")
    assert captured["notification_id"] == notification.notification_id
    assert captured["GSI5PK"] == "USER#user-1"
    expected_timestamp = notification.created_at.astimezone(timezone.utc).isoformat(
        timespec="microseconds"
    ).replace("+00:00", "Z")
    assert captured["GSI5SK"] == f"{expected_timestamp}#{notification.notification_id}"
    assert len(captured["created_at"].split(".")[-1].removesuffix("Z")) == 6


def test_notification_listing_uses_gsi5_chronological_key_pagination(monkeypatch) -> None:
    calls = []
    last_key = {
        "PK": "USER#u1",
        "SK": "NOTIFICATION#n1",
        "GSI5PK": "USER#u1",
        "GSI5SK": "2027-01-01T00:00:00.000001Z#n1",
    }

    class FakeTable:
        def query(self, **kwargs):
            calls.append(kwargs)
            return {
                "Items": [{
                    "notification_id": "n1",
                    "type": "assignment_ready",
                    "title": "Ready",
                    "message": "Names drawn",
                    "event_id": None,
                    "read": False,
                    "created_at": "2027-01-01T00:00:00.000001Z",
                }],
                "LastEvaluatedKey": last_key if len(calls) == 1 else None,
            }

    monkeypatch.setattr(notification_service, "get_app_table", lambda: FakeTable())

    first = notification_service.list_notifications("u1", 1, None)
    second = notification_service.list_notifications("u1", 1, first.next_token)

    assert calls[0]["IndexName"] == "GSI5"
    assert calls[0]["ScanIndexForward"] is False
    assert calls[1]["ExclusiveStartKey"] == last_key
    assert first.items[0].notification_id == second.items[0].notification_id == "n1"
    assert second.next_token is None


def test_dashboard_latest_notification_uses_gsi5_latest_key(monkeypatch) -> None:
    calls = []

    class FakeTable:
        def query(self, **kwargs):
            calls.append(kwargs)
            if kwargs.get("IndexName") == "GSI3":
                return {"Items": []}
            if kwargs.get("IndexName") == "GSI5":
                return {
                    "Items": [{
                        "notification_id": "latest",
                        "type": "invitation",
                        "title": "Invite",
                        "message": "You were invited",
                        "event_id": None,
                        "read": False,
                        "created_at": "2027-01-01T00:00:00.000001Z",
                    }]
                }
            return {"Items": []}

    class FakeUsersTable:
        def get_item(self, **kwargs):
            assert kwargs["ConsistentRead"] is True
            return {"Item": {"name": "Alex"}}

    monkeypatch.setattr(dashboard_service, "get_app_table", lambda: FakeTable())
    monkeypatch.setattr(dashboard_service, "get_users_table", lambda: FakeUsersTable())

    result = dashboard_service.get_dashboard_summary("u1")

    latest_call = next(call for call in calls if call.get("IndexName") == "GSI5")
    assert latest_call["ScanIndexForward"] is False
    assert latest_call["Limit"] == 1
    assert result.latest_notification.notification_id == "latest"


def test_secret_santa_queries_exact_gsi4_event_sort_key(monkeypatch) -> None:
    captured = {}

    class FakeTable:
        def get_item(self, Key, **kwargs):
            assert kwargs.get("ConsistentRead") is True
            if Key["SK"] == "METADATA":
                return {"Item": {"drawn": True, "budget": 35}}
            return {"Item": {"role": "participant"}}

        def query(self, **kwargs):
            captured.update(kwargs)
            return {
                "Items": [{
                    "giver_user_id": "giver-1",
                    "revealed": True,
                    "revealed_at": "2027-01-01T00:00:00Z",
                }]
            }

    monkeypatch.setattr(assignment_service, "get_app_table", lambda: FakeTable())
    monkeypatch.setattr(assignment_service, "_profile_name", lambda user_id: "Taylor")

    result = assignment_service.get_secret_santa("recipient-1", "event-1")

    assert "GSI4SK = :event_key" in captured["KeyConditionExpression"]
    assert captured["ExpressionAttributeValues"][":event_key"] == "EVENT#event-1"
    assert "FilterExpression" not in captured
    assert result.secret_santa_name == "Taylor"


def test_secret_santa_falls_back_to_strong_read_when_gsi4_is_delayed(monkeypatch) -> None:
    fallback_calls = []

    class FakeTable:
        def get_item(self, Key, **kwargs):
            assert kwargs.get("ConsistentRead") is True
            if Key["SK"] == "METADATA":
                return {"Item": {"drawn": True, "budget": 35}}
            return {"Item": {"role": "participant"}}

        def query(self, **kwargs):
            if kwargs.get("IndexName") == "GSI4":
                return {"Items": []}
            fallback_calls.append(kwargs)
            return {
                "Items": [
                    {
                        "giver_user_id": "unrelated-giver",
                        "matched_user_id": "someone-else",
                        "revealed": True,
                    },
                    {
                        "giver_user_id": "giver-1",
                        "matched_user_id": "recipient-1",
                        "revealed": True,
                        "revealed_at": "2027-01-01T00:00:00Z",
                    },
                ]
            }

    monkeypatch.setattr(assignment_service, "get_app_table", lambda: FakeTable())
    monkeypatch.setattr(assignment_service, "_profile_name", lambda user_id: user_id)

    result = assignment_service.get_secret_santa("recipient-1", "event-1")

    assert fallback_calls[0]["ConsistentRead"] is True
    assert result.secret_santa_name == "giver-1"


def test_signed_pagination_token_is_valid_and_context_bound() -> None:
    token = encode_last_key({"PK": "EVENT#cabin", "SK": "PARTICIPANT#u1"}, "participants:event=cabin")

    assert decode_last_key(token, "participants:event=cabin") == {
        "PK": "EVENT#cabin",
        "SK": "PARTICIPANT#u1",
    }
    try:
        decode_last_key(token, "participants:event=other")
    except BusinessRuleError:
        pass
    else:
        raise AssertionError("Cursor context must be enforced")


def test_tampered_and_malformed_pagination_tokens_are_rejected() -> None:
    token = encode_last_key({"PK": "EVENT#cabin"}, "events:discover")
    payload, signature = token.split(".", 1)
    tampered_payload = ("A" if payload[0] != "A" else "B") + payload[1:]
    tampered = f"{tampered_payload}.{signature}"

    for invalid in ("", "%%%%", "a.b.c", tampered):
        try:
            decode_last_key(invalid, "events:discover")
        except BusinessRuleError:
            pass
        else:
            raise AssertionError("Invalid cursor should be rejected")


def test_invalid_decimal_pagination_value_is_rejected() -> None:
    try:
        encode_last_key({"value": Decimal("NaN")}, "test")
    except BusinessRuleError:
        pass
    else:
        raise AssertionError("NaN cursor values should be rejected")


def test_pagination_cursor_rejects_another_user_context() -> None:
    token = encode_last_key(
        {"PK": "USER#user-1", "SK": "WISHLIST#item-1"},
        "wishlist:user=user-1:limit=20",
    )

    try:
        decode_last_key(token, "wishlist:user=user-2:limit=20")
    except BusinessRuleError:
        pass
    else:
        raise AssertionError("A cursor must not be reusable by another user")


def test_pagination_cursor_rejects_changed_limit_or_scope() -> None:
    token = encode_last_key(
        {"PK": "EVENT#cabin", "SK": "METADATA"},
        "events:discover:user=user-1:role=all:status=all:limit=20",
    )

    for context in (
        "events:discover:user=user-1:role=all:status=all:limit=10",
        "events:memberships:user=user-1:role=all:status=all:limit=20",
        "events:discover:user=user-1:role=hosting:status=all:limit=20",
    ):
        try:
            decode_last_key(token, context)
        except BusinessRuleError:
            pass
        else:
            raise AssertionError("A cursor must match endpoint scope, filters, and limit")


def test_pagination_helpers_reject_empty_context() -> None:
    for operation in (
        lambda: encode_last_key({"PK": "EVENT#cabin"}, ""),
        lambda: decode_last_key("opaque", ""),
    ):
        try:
            operation()
        except BusinessRuleError:
            pass
        else:
            raise AssertionError("Pagination helpers must require a specific context")


def test_participant_query_paginates_all_pages(monkeypatch) -> None:
    calls = []

    class FakeTable:
        def query(self, **kwargs):
            calls.append(kwargs)
            if len(calls) == 1:
                return {
                    "Items": [{"user_id": "u1"}],
                    "LastEvaluatedKey": {"PK": "EVENT#e1", "SK": "PARTICIPANT#u1"},
                }
            return {"Items": [{"user_id": "u2"}]}

    monkeypatch.setattr(assignment_service, "get_app_table", lambda: FakeTable())

    participants = assignment_service._participants("e1")

    assert [participant["user_id"] for participant in participants] == ["u1", "u2"]
    assert all(call.get("ConsistentRead") is True for call in calls)


def test_mark_all_read_paginates_all_notifications(monkeypatch) -> None:
    calls = []
    updates = []

    class FakeTable:
        def query(self, **kwargs):
            calls.append(kwargs)
            if len(calls) == 1:
                return {
                    "Items": [{"PK": "USER#u1", "SK": "NOTIFICATION#n1", "notification_id": "n1", "read": False}],
                    "LastEvaluatedKey": {"PK": "USER#u1", "SK": "NOTIFICATION#n1"},
                }
            return {"Items": [{"PK": "USER#u1", "SK": "NOTIFICATION#n2", "notification_id": "n2", "read": False}]}

        def update_item(self, **kwargs):
            updates.append(kwargs)

    monkeypatch.setattr(notification_service, "get_app_table", lambda: FakeTable())

    notification_service.mark_all_read("u1")

    assert len(calls) == 2
    assert len(updates) == 2


def test_wishlist_matched_query_paginates_all_items(monkeypatch) -> None:
    calls = []

    class FakeTable:
        def get_item(self, Key, **kwargs):
            assert kwargs.get("ConsistentRead") is True
            if Key["SK"] == "METADATA":
                return {"Item": {"drawn": True, "deleting": False, "budget": 25}}
            if Key["SK"].startswith("PARTICIPANT#"):
                return {"Item": {"role": "participant"}}
            return {"Item": {"matched_user_id": "u2"}}

        def query(self, **kwargs):
            calls.append(kwargs)
            if len(calls) == 1:
                return {
                    "Items": [{"wishlist_item_id": "i1", "title": "One", "description": "", "price": 10, "tag": "nice_to_have", "image": "", "created_at": "2027-01-01T00:00:00Z", "updated_at": "2027-01-01T00:00:00Z"}],
                    "LastEvaluatedKey": {"PK": "USER#u2", "SK": "WISHLIST#i1"},
                }
            return {"Items": [{"wishlist_item_id": "i2", "title": "Two", "description": "", "price": 12, "tag": "most_wanted", "image": "", "created_at": "2027-01-02T00:00:00Z", "updated_at": "2027-01-02T00:00:00Z"}]}

    from app.services import wishlist_service as ws

    monkeypatch.setattr(ws, "get_app_table", lambda: FakeTable())
    monkeypatch.setattr(ws, "get_users_table", lambda: type("T", (), {"get_item": lambda self, Key, **kwargs: {"Item": {"name": "Jamie"}}})())

    result = ws.get_matched_wishlist("u1", "e1")

    assert len(calls) == 2
    assert all(call["ConsistentRead"] is True for call in calls)
    assert [item.title for item in result.items] == ["One", "Two"]


def test_participant_listing_rejects_deleting_event(monkeypatch) -> None:
    class FakeTable:
        def get_item(self, Key, **kwargs):
            assert kwargs.get("ConsistentRead") is True
            if Key["SK"] == "METADATA":
                return {"Item": {"deleting": True}}
            raise AssertionError("Membership lookup should not occur")

    monkeypatch.setattr(participant_service, "get_app_table", lambda: FakeTable())

    try:
        participant_service.list_participants("u1", "e1", 20, None)
    except ConflictError:
        pass
    else:
        raise AssertionError("Deleting events must reject participant listing")


def test_transaction_conditional_error_is_a_conflict() -> None:
    exc = ClientError(
        {
            "Error": {
                "Code": "TransactionCanceledException",
                "Message": "Transaction cancelled",
            },
            "CancellationReasons": [
                {"Code": "ConditionalCheckFailed"},
            ],
        },
        "TransactWriteItems",
    )

    translated = dynamodb_error(exc, "Name draw")

    assert isinstance(translated, ConflictError)


def test_transaction_validation_error_is_a_business_rule() -> None:
    exc = ClientError(
        {
            "Error": {
                "Code": "TransactionCanceledException",
                "Message": "Transaction cancelled",
            },
            "CancellationReasons": [
                {"Code": "ValidationError"},
            ],
        },
        "TransactWriteItems",
    )

    translated = dynamodb_error(exc, "Name draw")

    assert isinstance(translated, BusinessRuleError)


def test_event_creation_retries_invite_reservation_collision(monkeypatch) -> None:
    transaction_attempts = []

    collision = ClientError(
        {
            "Error": {
                "Code": "TransactionCanceledException",
                "Message": "Transaction cancelled",
            },
            "CancellationReasons": [
                {"Code": "None"},
                {"Code": "None"},
                {"Code": "ConditionalCheckFailed"},
            ],
        },
        "TransactWriteItems",
    )

    class FakeClient:
        def transact_write_items(self, **kwargs):
            transaction_attempts.append(kwargs)
            if len(transaction_attempts) == 1:
                raise collision

    class FakeTable:
        name = "SecretSantaData"

        class Meta:
            client = FakeClient()

        meta = Meta()

        def query(self, **kwargs):
            return {"Items": []}

        def get_item(self, Key, **kwargs):
            if Key["SK"] == "METADATA":
                return {"Item": None}
            return {
                "Item": {
                    "role": "host",
                    "user_id": "host-user",
                }
            }

    fake_table = FakeTable()
    monkeypatch.setattr(event_service, "get_app_table", lambda: fake_table)
    monkeypatch.setattr(
        event_service,
        "get_users_table",
        lambda: type(
            "FakeUsers",
            (),
            {
                "get_item": lambda self, Key, **kwargs: {
                    "Item": {
                        "name": "Host",
                        "email": "host@example.com",
                    }
                }
            },
        )(),
    )
    generated_codes = iter(["COLLIDE1", "FRESH002"])
    monkeypatch.setattr(event_service, "_generate_invite_code", lambda: next(generated_codes))

    response = event_service.create_event(
        "host-user",
        EventCreate(
            name="Cabin",
            description="Annual exchange",
            event_date=datetime(2027, 1, 10, 18, tzinfo=timezone.utc),
            budget=35,
        ),
    )

    assert len(transaction_attempts) == 2
    assert response.invite_code == "FRESH002"
    created_event = transaction_attempts[-1]["TransactItems"][0]["Put"]["Item"]
    normalized_date = "2027-01-10T18:00:00.000000Z"
    assert created_event["event_date"] == {"S": normalized_date}
    assert created_event["GSI2SK"]["S"] == (
        f"{normalized_date}#{created_event['event_id']['S']}"
    )


def test_event_creation_does_not_retry_unrelated_transaction_failure(monkeypatch) -> None:
    transaction_attempts = []

    validation_error = ClientError(
        {
            "Error": {
                "Code": "TransactionCanceledException",
                "Message": "Transaction cancelled",
            },
            "CancellationReasons": [
                {"Code": "None"},
                {"Code": "None"},
                {"Code": "ValidationError"},
            ],
        },
        "TransactWriteItems",
    )

    class FakeClient:
        def transact_write_items(self, **kwargs):
            transaction_attempts.append(kwargs)
            raise validation_error

    class FakeTable:
        name = "SecretSantaData"

        class Meta:
            client = FakeClient()

        meta = Meta()

        def query(self, **kwargs):
            return {"Items": []}

    fake_table = FakeTable()
    monkeypatch.setattr(event_service, "get_app_table", lambda: fake_table)
    monkeypatch.setattr(
        event_service,
        "get_users_table",
        lambda: type(
            "FakeUsers",
            (),
            {
                "get_item": lambda self, Key, **kwargs: {
                    "Item": {
                        "name": "Host",
                        "email": "host@example.com",
                    }
                }
            },
        )(),
    )

    try:
        event_service.create_event(
            "host-user",
            EventCreate(
                name="Cabin",
                description="Annual exchange",
                event_date=datetime(2027, 1, 10, 18, tzinfo=timezone.utc),
                budget=35,
            ),
        )
    except BusinessRuleError:
        pass
    else:
        raise AssertionError("Unrelated transaction failure must not be retried")

    assert len(transaction_attempts) == 1
