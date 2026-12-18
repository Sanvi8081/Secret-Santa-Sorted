# API Contract — Milestone 2

This document is the Phase A contract for the API layer. It describes the
frontend's existing data needs without defining DynamoDB tables, keys,
indexes, or attribute names.

## Conventions

- Base path: `/api/v1`
- Health remains public at `/health`
- JSON request and response bodies only
- Field names use `snake_case`
- IDs are strings
- Timestamps use ISO-8601 UTC strings
- List responses use:
  ```json
  {"items": [], "next_token": null}
  ```
- List query parameters:
  - `limit`: integer from 1 to 100, default 20
  - `next_token`: opaque cursor string or omitted
- Standard error body:
  ```json
  {"detail": "Human-readable message", "code": "SOME_CODE"}
  ```
- Authentication: Cognito user claims in production. Local development may use
  `X-Dev-User-Id` only when `ENVIRONMENT=local` and `ALLOW_DEV_AUTH=true`.
- Every endpoint below except `/health` requires a current user.
- `user_id` is passed explicitly from the auth dependency to every service
  function. Services own permission and ownership checks.

## Endpoint table

| Method | Path | Purpose | Auth | Request | Success | Errors | Frontend need | Service |
|---|---|---|---|---|---|---|---|---|
| GET | `/health` | API health | Public | None | 200 `HealthResponse` | 500 | All pages / monitoring | None |
| GET | `/api/v1/dashboard` | Dashboard summary and journey state | Cognito user | None | 200 `DashboardSummaryResponse` | 401, 404 | `frontend/src/App.jsx` `DashboardPage` | `dashboard_service.get_dashboard_summary` |
| GET | `/api/v1/me` | Current profile | Cognito user | None | 200 `UserResponse` | 401, 404 | `My Profile`, `Edit Profile` | `user_service.get_user` |
| PATCH | `/api/v1/me` | Update current profile | Cognito user | `UserUpdate` | 200 `UserResponse` | 401, 404, 409, 422 | `Edit Profile` | `user_service.update_user` |
| GET | `/api/v1/me/settings` | Current notification settings | Cognito user | None | 200 `SettingsResponse` | 401, 404 | `Settings` | `user_service.get_settings` |
| PATCH | `/api/v1/me/settings` | Update notification settings | Cognito user | `SettingsUpdate` | 200 `SettingsResponse` | 401, 404, 422 | `Settings` | `user_service.update_settings` |
| GET | `/api/v1/events` | List events for the current user | Cognito user | Query: `scope`, `role`, `status`, `limit`, `next_token` | 200 `EventListResponse` | 401, 422 | Dashboard, Events tabs, event switcher | `event_service.list_events` |
| POST | `/api/v1/events` | Create event | Cognito user | `EventCreate` | 201 `EventResponse` | 401, 409, 422 | Create Event | `event_service.create_event` |
| GET | `/api/v1/events/{event_id}` | Get event detail | Cognito user | Path `event_id` | 200 `EventResponse` | 401, 403, 404 | Event detail | `event_service.get_event` |
| PATCH | `/api/v1/events/{event_id}` | Update event | Cognito user | Path `event_id`, `EventUpdate` | 200 `EventResponse` | 401, 403, 404, 409, 422 | Event detail (host) | `event_service.update_event` |
| DELETE | `/api/v1/events/{event_id}` | Delete event | Cognito user | Path `event_id` | 204 | 401, 403, 404, 409 | Event detail (host) | `event_service.delete_event` |
| POST | `/api/v1/events/join` | Join event with invite code | Cognito user | `EventJoin` | 201 `EventResponse` | 401, 404, 409, 400, 422 | Join Event | `event_service.join_event` |
| POST | `/api/v1/events/{event_id}/leave` | Leave event | Cognito user | Path `event_id` | 204 | 401, 403, 404, 409 | Event detail / Events | `event_service.leave_event` |
| GET | `/api/v1/events/{event_id}/participants` | List participants | Cognito user | Path `event_id`, query `limit`, `next_token` | 200 `ParticipantListResponse` | 401, 403, 404, 422 | Participants page, event detail initials | `participant_service.list_participants` |
| DELETE | `/api/v1/events/{event_id}/participants/{participant_id}` | Remove participant | Cognito user | Path IDs | 204 | 401, 403, 404, 409 | Manage Participants | `participant_service.remove_participant` |
| GET | `/api/v1/me/wishlist` | List current user's wishlist | Cognito user | Query `limit`, `next_token` | 200 `WishlistListResponse` | 401, 422 | My Wishlist, Dashboard wishlist peek | `wishlist_service.list_my_wishlist` |
| POST | `/api/v1/me/wishlist` | Add wishlist item | Cognito user | `WishlistCreate` | 201 `WishlistItemResponse` | 401, 409, 422 | My Wishlist add modal | `wishlist_service.create_wishlist_item` |
| PATCH | `/api/v1/me/wishlist/{wishlist_item_id}` | Update wishlist item | Cognito user | Path `wishlist_item_id`, `WishlistUpdate` | 200 `WishlistItemResponse` | 401, 403, 404, 409, 422 | My Wishlist edit modal | `wishlist_service.update_wishlist_item` |
| DELETE | `/api/v1/me/wishlist/{wishlist_item_id}` | Delete wishlist item | Cognito user | Path `wishlist_item_id` | 204 | 401, 403, 404, 409 | My Wishlist remove action | `wishlist_service.delete_wishlist_item` |
| GET | `/api/v1/events/{event_id}/matched-wishlist` | Get matched person's wishlist | Cognito user | Path `event_id` | 200 `MatchedWishlistResponse` | 401, 403, 404, 400 | Assignment reveal / Friend's Wishlist | `wishlist_service.get_matched_wishlist` |
| POST | `/api/v1/events/{event_id}/draw` | Host draws names | Cognito user | Path `event_id` | 200 `DrawResponse` | 401, 403, 404, 409, 400 | Event detail Draw Names | `assignment_service.draw_names` |
| GET | `/api/v1/events/{event_id}/assignment` | Get current user's assignment | Cognito user | Path `event_id` | 200 `AssignmentResponse` | 401, 403, 404, 400 | Assignment reveal | `assignment_service.get_assignment` |
| POST | `/api/v1/events/{event_id}/assignment/reveal` | Mark assignment revealed | Cognito user | Path `event_id` | 200 `AssignmentResponse` | 401, 403, 404, 409, 400 | Assignment reveal gift box | `assignment_service.reveal_assignment` |
| GET | `/api/v1/events/{event_id}/secret-santa` | Get who is the current user's Secret Santa | Cognito user | Path `event_id` | 200 `SecretSantaResponse` | 401, 403, 404, 400 | `/event/{id}/santa` route | `assignment_service.get_secret_santa` |
| GET | `/api/v1/notifications` | List notifications | Cognito user | Query `limit`, `next_token` | 200 `NotificationListResponse` | 401, 422 | Notifications page, dashboard latest notification | `notification_service.list_notifications` |
| GET | `/api/v1/notifications/unread-count` | Get unread count | Cognito user | None | 200 `UnreadCountResponse` | 401 | Top navigation bell | `notification_service.get_unread_count` |
| POST | `/api/v1/notifications/{notification_id}/read` | Mark one notification read | Cognito user | Path `notification_id` | 204 | 401, 403, 404 | Notifications page | `notification_service.mark_notification_read` |
| POST | `/api/v1/notifications/read-all` | Mark all notifications read | Cognito user | None | 204 | 401 | Notifications page | `notification_service.mark_all_read` |

### Endpoint additions and removals

- Added `scope` to event list to represent the frontend's "Hosting & attending"
  versus "Discover" tabs. `role` and `status` remain available filters.
- Added `GET /dashboard` because the dashboard otherwise needs profile,
  event, wishlist, notification, and journey data in multiple calls.
- Added `GET /events/{event_id}/secret-santa` because the frontend has a
  separate `/event/{id}/santa` route that displays who selected the user.
- Kept `/health` outside `/api/v1` because it is a public infrastructure check.
- Removed any endpoint for Cognito sign-in, sign-up, verification, or password
  reset. Those actions remain in the frontend's Cognito Amplify service.
- Removed all storage-specific endpoints. The contract exposes UI concepts only.

## Request and response models

### Common

`ErrorResponse`

```json
{"detail": "Human-readable message", "code": "SOME_CODE"}
```

`PaginationResponse`

```json
{"items": [], "next_token": null}
```

`next_token` is opaque. Clients must not parse or construct it.

### User and settings

`UserResponse`

```json
{
  "user_id": "string",
  "name": "Alex Noel",
  "email": "alex@example.com",
  "description": "Big fan of thoughtful gifts.",
  "created_at": "2027-01-01T00:00:00Z",
  "updated_at": "2027-01-01T00:00:00Z"
}
```

`UserUpdate`

```json
{
  "name": "Alex Noel",
  "email": "alex@example.com",
  "description": "Big fan of thoughtful gifts."
}
```

All fields are optional in PATCH. Unknown fields are rejected.

`SettingsResponse`

```json
{
  "exchange_reminders": true,
  "invitation_updates": true,
  "wishlist_updates": false
}
```

`SettingsUpdate` contains the same fields, all optional.

### Events

`EventCreate`

```json
{
  "name": "Christmas at the Cabin",
  "description": "Our annual cozy cabin exchange.",
  "event_date": "2027-01-10T18:00:00Z",
  "budget": 35.0
}
```

`EventUpdate` contains optional `name`, `description`, `event_date`, and
`budget`.

`EventResponse`

```json
{
  "event_id": "cabin",
  "name": "Christmas at the Cabin",
  "description": "Our annual cozy cabin exchange.",
  "event_date": "2027-01-10T18:00:00Z",
  "budget": 35.0,
  "participant_count": 5,
  "status": "names_drawn",
  "role": "hosting",
  "drawn": true,
  "invite_code": "CABIN25",
  "created_at": "2026-12-01T12:00:00Z",
  "updated_at": "2026-12-10T12:00:00Z"
}
```

`invite_code` is omitted or null for users who should not see it. Event status
enum: `waiting_for_draw`, `names_drawn`. Event role enum: `hosting`,
`attending`.

`EventJoin`

```json
{"invite_code": "MERRY26"}
```

`EventListResponse`

```json
{
  "items": [],
  "next_token": null
}
```

### Participants

`ParticipantResponse`

```json
{
  "participant_id": "participant-1",
  "name": "Alex Noel",
  "email": "alex@example.com",
  "role": "host",
  "is_current_user": true,
  "joined_at": "2026-12-01T12:00:00Z"
}
```

Participant role enum: `host`, `participant`. Assignment details are never
included in participant responses.

### Wishlist

`WishlistCreate`

```json
{
  "title": "Cabin Knit Socks",
  "description": "A little extra warmth for slow winter mornings.",
  "price": 18.0,
  "tag": "most_wanted",
  "image": "🧦"
}
```

`WishlistUpdate` contains optional fields from `WishlistCreate`.

`WishlistItemResponse`

```json
{
  "wishlist_item_id": "item-1",
  "title": "Cabin Knit Socks",
  "description": "A little extra warmth for slow winter mornings.",
  "price": 18.0,
  "tag": "most_wanted",
  "image": "🧦",
  "created_at": "2026-12-01T12:00:00Z",
  "updated_at": "2026-12-01T12:00:00Z"
}
```

Wishlist tag enum: `most_wanted`, `nice_to_have`. `image` is a frontend-safe
string; its exact meaning is open below.

`MatchedWishlistResponse`

```json
{
  "event_id": "cabin",
  "matched_user_name": "Jamie Parker",
  "budget": 35.0,
  "items": []
}
```

### Assignments

`AssignmentResponse`

```json
{
  "event_id": "cabin",
  "matched_user_id": "user-2",
  "matched_user_name": "Jamie Parker",
  "budget": 35.0,
  "revealed": false,
  "revealed_at": null
}
```

`SecretSantaResponse`

```json
{
  "event_id": "cabin",
  "secret_santa_name": "Taylor Blake",
  "revealed": false,
  "revealed_at": null
}
```

`DrawResponse`

```json
{
  "event_id": "cabin",
  "drawn_at": "2026-12-10T12:00:00Z",
  "participant_count": 5
}
```

### Notifications

`NotificationResponse`

```json
{
  "notification_id": "notification-1",
  "type": "assignment_ready",
  "title": "Your match is ready!",
  "message": "The names have been drawn for Christmas at the Cabin.",
  "event_id": "cabin",
  "read": false,
  "created_at": "2026-12-10T12:00:00Z"
}
```

Notification type enum: `assignment_ready`, `exchange_upcoming`,
`wishlist_updated`, `invitation`. `NotificationListResponse` is a paginated
list.

### Dashboard

`DashboardSummaryResponse`

```json
{
  "user_name": "Alex",
  "days_until_next_exchange": 12,
  "journey_step": "reveal",
  "current_event_id": "cabin",
  "exchange_count": 2,
  "draw_complete_count": 1,
  "wishlist_count": 2,
  "exchanges": [],
  "latest_notification": null,
  "wishlist_peek": []
}
```

Journey step enum: `join`, `wishlist`, `draw`, `reveal`, `gift`.

## Service contract

The API routes call plain functions in `app/services/`. The authenticated
`user_id` is always the first explicit parameter. The service owner is
responsible for ownership and permission checks.

### `user_service.py`

```python
get_user(user_id: str) -> UserResponse
```

Returns the current user's profile. May raise `NotFoundError`.

```python
update_user(user_id: str, update: UserUpdate) -> UserResponse
```

Updates the current user's profile. May raise `NotFoundError`,
`ConflictError`, or `BusinessRuleError`.

```python
get_settings(user_id: str) -> SettingsResponse
```

Returns notification preferences. May raise `NotFoundError`.

```python
update_settings(
    user_id: str,
    update: SettingsUpdate,
) -> SettingsResponse
```

Updates notification preferences. May raise `NotFoundError`.

### `event_service.py`

```python
list_events(
    user_id: str,
    scope: EventScope,
    role: EventRole | None,
    status: EventStatus | None,
    limit: int,
    next_token: str | None,
) -> EventListResponse
```

Lists hosting/attending or discoverable events. May raise
`BusinessRuleError`.

```python
create_event(user_id: str, request: EventCreate) -> EventResponse
```

Creates an event owned by the user. May raise `ConflictError` or
`BusinessRuleError`.

```python
get_event(user_id: str, event_id: str) -> EventResponse
```

Gets an event visible to the user. May raise `ForbiddenError` or
`NotFoundError`.

```python
update_event(
    user_id: str,
    event_id: str,
    request: EventUpdate,
) -> EventResponse
```

Updates an event. Only the host may update it. May raise `ForbiddenError`,
`NotFoundError`, `ConflictError`, or `BusinessRuleError`.

```python
delete_event(user_id: str, event_id: str) -> None
```

Deletes an event. Only the host may delete it. May raise `ForbiddenError`,
`NotFoundError`, or `ConflictError`.

```python
join_event(user_id: str, invite_code: str) -> EventResponse
```

Joins an event by invite code. May raise `NotFoundError`, `ConflictError`,
or `BusinessRuleError`.

```python
leave_event(user_id: str, event_id: str) -> None
```

Leaves an event. Hosts cannot leave their own event. May raise
`ForbiddenError`, `NotFoundError`, or `ConflictError`.

### `participant_service.py`

```python
list_participants(
    user_id: str,
    event_id: str,
    limit: int,
    next_token: str | None,
) -> ParticipantListResponse
```

Lists participants visible to the current user. May raise `ForbiddenError` or
`NotFoundError`.

```python
remove_participant(
    user_id: str,
    event_id: str,
    participant_id: str,
) -> None
```

Removes a participant. Only the host may remove them. May raise
`ForbiddenError`, `NotFoundError`, or `ConflictError`.

### `wishlist_service.py`

```python
list_my_wishlist(
    user_id: str,
    limit: int,
    next_token: str | None,
) -> WishlistListResponse
```

Lists the current user's wishlist. May raise `NotFoundError`.

```python
create_wishlist_item(
    user_id: str,
    request: WishlistCreate,
) -> WishlistItemResponse
```

Creates one wishlist item. May raise `ConflictError` or `BusinessRuleError`.

```python
update_wishlist_item(
    user_id: str,
    wishlist_item_id: str,
    request: WishlistUpdate,
) -> WishlistItemResponse
```

Updates an owned wishlist item. May raise `ForbiddenError`, `NotFoundError`,
`ConflictError`, or `BusinessRuleError`.

```python
delete_wishlist_item(
    user_id: str,
    wishlist_item_id: str,
) -> None
```

Deletes an owned wishlist item. May raise `ForbiddenError`, `NotFoundError`,
or `ConflictError`.

```python
get_matched_wishlist(
    user_id: str,
    event_id: str,
) -> MatchedWishlistResponse
```

Returns the matched user's wishlist only after assignment is available.
May raise `ForbiddenError`, `NotFoundError`, or `BusinessRuleError`.

### `assignment_service.py`

```python
draw_names(user_id: str, event_id: str) -> DrawResponse
```

Draws names for an event. Only the host may draw. May raise `ForbiddenError`,
`NotFoundError`, `ConflictError`, or `BusinessRuleError`.

```python
get_assignment(user_id: str, event_id: str) -> AssignmentResponse
```

Gets the current user's assignment. May raise `ForbiddenError`,
`NotFoundError`, or `BusinessRuleError`.

```python
reveal_assignment(user_id: str, event_id: str) -> AssignmentResponse
```

Marks the current user's assignment revealed. May raise `ForbiddenError`,
`NotFoundError`, `ConflictError`, or `BusinessRuleError`.

```python
get_secret_santa(user_id: str, event_id: str) -> SecretSantaResponse
```

Gets who selected the current user. May raise `ForbiddenError`,
`NotFoundError`, or `BusinessRuleError`.

### `notification_service.py`

```python
list_notifications(
    user_id: str,
    limit: int,
    next_token: str | None,
) -> NotificationListResponse
```

Lists the current user's notifications. May raise `NotFoundError`.

```python
get_unread_count(user_id: str) -> UnreadCountResponse
```

Returns the current unread count. May raise `NotFoundError`.

```python
mark_notification_read(
    user_id: str,
    notification_id: str,
) -> None
```

Marks one owned notification read. May raise `ForbiddenError` or
`NotFoundError`.

```python
mark_all_read(user_id: str) -> None
```

Marks all owned notifications read. May raise `NotFoundError`.

### `dashboard_service.py`

```python
get_dashboard_summary(user_id: str) -> DashboardSummaryResponse
```

Returns greeting, journey state, exchange counts, latest notification, and
wishlist preview. May raise `NotFoundError`.

## Open questions for the backend-logic owner

1. What should `scope=discover` mean? The frontend currently shows the same
   demo events in both tabs.
2. What event status values are authoritative? The contract proposes
   `waiting_for_draw` and `names_drawn`.
3. What currency does `budget` and wishlist `price` use? The frontend uses
   dollar-like values but no currency field.
4. Is `image` a URL, an emoji, or a frontend-controlled key? The current demo
   uses emoji.
5. Is the profile email editable? Cognito email changes may require verification.
6. Which fields are visible to a participant versus the host? `invite_code`
   should be host-only, and assignment details must remain private.
7. Can a host leave an event? The contract assumes hosts cannot leave.
8. Can a participant be removed after names are drawn? The contract proposes a
   conflict.
9. Is assignment reveal a one-way state, or can it be reset?
10. Does the `secret-santa` endpoint need a reveal state separate from the
    matched-person assignment?
11. Should notification `type` values be exact enum strings or free-form?
12. Should dashboard journey step be computed from event and wishlist state,
    or stored?
13. Does API Gateway use a stage prefix that should populate `API_ROOT_PATH`?
