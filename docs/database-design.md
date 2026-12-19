# DynamoDB Database Design

## Deployment and billing

Create two tables in `ap-south-1`, using on-demand (`PAY_PER_REQUEST`) billing:
`Users` and `SecretSantaData`. The backend defaults `AWS_REGION` to
`ap-south-1`; an explicit region override remains supported. The table names can be overridden by the
application's `USERS_TABLE_NAME` and `APP_TABLE_NAME` settings. Each table uses
the string partition key `PK` and string sort key `SK`. Create the five GSIs
below on `SecretSantaData`. This document is a proposal only; the application
does not create or modify AWS resources.

All keys and timestamps are DynamoDB String (`S`) values. Integers and monetary
values are DynamoDB Number (`N`); booleans are DynamoDB Boolean (`BOOL`). An
optional value explicitly stored as Python `None` is DynamoDB NULL (`NULL`).
Do not use NULL or any non-string value in an index key. In particular,
notification `event_id`, profile `description`, and assignment `revealed_at`
may be NULL; their indexed keys are always non-null strings. Cognito passwords
and tokens are never stored.

## Tables and entity attributes

### `Users`

| Entity / key | Attributes and DynamoDB types |
|---|---|
| Profile: `PK=USER#<Cognito sub>`, `SK=PROFILE` | `user_id` S, `name` S, `email` S, `description` NULL or S, `exchange_reminders` BOOL, `invitation_updates` BOOL, `wishlist_updates` BOOL, `created_at` S, `updated_at` S |

`email` is populated from Cognito and is not editable through profile updates.
Provisioning uses a conditional put to prevent duplicate profile creation;
existing profiles are not overwritten by missing Cognito claims.

### `SecretSantaData`

| Entity / key | Attributes and DynamoDB types |
|---|---|
| Event: `PK=EVENT#<event_id>`, `SK=METADATA` | `entity_type` S, `event_id` S, `name` S, `description` NULL or S, `event_date` S (UTC ISO-8601 with six fractional digits), `budget` N, `participant_count` N, `membership_version` N, `status` S, `drawn` BOOL, `invite_code` S, `public` BOOL, `created_at` S, `updated_at` S; optional `drawn_at` S, `deleting` BOOL, `deleted_at` S; GSI1/GSI2 attributes as specified below |
| Participant: `PK=EVENT#<event_id>`, `SK=PARTICIPANT#<Cognito sub>` | `entity_type` S, `event_id` S, `user_id` S, `name` S, `email` S, `role` S (`host` or `participant`), `joined_at` S, `GSI3PK` S, `GSI3SK` S |
| Assignment: `PK=EVENT#<event_id>`, `SK=ASSIGNMENT#<giver_sub>` | `entity_type` S, `event_id` S, `giver_user_id` S, `matched_user_id` S, `revealed` BOOL, `revealed_at` NULL or S, `created_at` S, `GSI4PK` S, `GSI4SK` S |
| Wishlist item: `PK=USER#<Cognito sub>`, `SK=WISHLIST#<item_id>` | `entity_type` S, `wishlist_item_id` S, `user_id` S, `title` S, `description` NULL or S, `price` N, `tag` S, `image` S, `created_at` S, `updated_at` S |
| Notification: `PK=USER#<Cognito sub>`, `SK=NOTIFICATION#<notification_id>` | `entity_type` S, `notification_id` S, `type` S, `title` S, `message` S, `event_id` NULL or S, `read` BOOL, `created_at` S, `GSI5PK` S, `GSI5SK` S |
| Invite reservation: `PK=INVITE#<invite_code>`, `SK=RESERVATION` | `entity_type` S, `invite_code` S, `event_id` S, `created_at` S |

An event is public by default in the current API. Its discoverability keys are
present only while public. `deleting`, `deleted_at`, and `drawn_at` are absent
until set. `membership_version` is incremented atomically with join, leave, or
participant removal and checked by draw/update transactions.

## Global secondary indexes

Use `ALL` projection for each GSI. The services need non-key entity attributes
from index results (for example event response fields, assignment reveal
fields, and notification response fields); `ALL` avoids follow-up reads and
does not require changing current service behavior.

| Index | Partition key / sort key | Indexed entity and key values | Access patterns |
|---|---|---|---|
| GSI1 | `GSI1PK` S / `GSI1SK` S | Event: `INVITE#<invite_code>` / `EVENT#<event_id>` | Resolve an invite code to its event when joining. Invite uniqueness is reserved transactionally with the separate `INVITE#<code>/RESERVATION` item; event creation retries only reservation collisions. |
| GSI2 | `GSI2PK` S / `GSI2SK` S | Public event: `DISCOVERABLE` / `<UTC event_date>#<event_id>` | Discover events, ordered by event date; supports key-based pagination. |
| GSI3 | `GSI3PK` S / `GSI3SK` S | Participant: `USER#<Cognito sub>` / `PARTICIPANT#<event_id>` | List the authenticated user's hosting/attending events and dashboard memberships. GSI results are hints; authorization-sensitive membership checks use strongly consistent base-table reads. |
| GSI4 | `GSI4PK` S / `GSI4SK` S | Assignment: `RECIPIENT#<recipient_sub>` / `EVENT#<event_id>` | Find the giver whose assignment names the authenticated user as recipient. If the eventually consistent index has not propagated a committed draw, the service falls back to a strongly consistent assignment-partition query and returns no other user's assignment. |
| GSI5 | `GSI5PK` S / `GSI5SK` S | Notification: `USER#<Cognito sub>` / `<fixed-width UTC timestamp>#<notification_id>` | Chronological notification list and dashboard latest-notification lookup. Listing uses descending keyset pagination via DynamoDB `LastEvaluatedKey`; no UUID sorting or client-side offset is used. |

GSI5 timestamps are UTC ISO-8601 strings with exactly six fractional-second
digits (for example `2027-01-10T18:00:00.123456Z`). The notification UUID is
the tie-breaker, so the complete sort key is unique and sorts chronologically.
GSI5, like every GSI, is eventually consistent; an immediately created
notification can take time to appear in list/dashboard index results.

GSI2 uses the same fixed-width UTC format for event dates:
`<YYYY-MM-DD>T<HH:MM:SS>.<six digits>Z#<event_id>`. All create and update
operations normalize event dates before storing `event_date` or composing
`GSI2SK`, so lexicographic sort order matches chronological order.

## Access patterns and transactional requirements

| Operation | Table/index access | Consistency / protection |
|---|---|---|
| Provision/get/update profile | `Users` direct key | Conditional initial put; strongly consistent profile reads; partial update expressions; Cognito email is not changed by application profile updates. |
| Create/list/update/delete wishlist | `SecretSantaData` user partition | Strongly consistent base-table query/get for own wishlist; conditional put/update/delete to handle duplicates and concurrent deletion. |
| Read another participant's wishlist | Strong reads of event metadata, caller membership, and caller assignment; then query matched user's wishlist partition | Only the caller's actual assigned recipient is accessible, after draw; query every DynamoDB page. |
| Create event and host membership | `SecretSantaData` transaction for event, participant, and invite reservation | Conditional puts make event, membership, and invite code reservation atomic; retry only invite-reservation collision. |
| Discover events | GSI2 | Eventually consistent query and signed, scope-bound key cursor. |
| List user's events | GSI3, then direct event and participant keys | GSI3 is eventually consistent; validate current membership with strong base-table reads. |
| Join by invite | GSI1 to locate candidate, then direct event/member keys | Event/member state validated and membership plus event counter/version updated transactionally. The transaction condition enforces a maximum of 99 participants including the host. |
| List/remove participants | Event partition query and direct keys | Event/member reads are strongly consistent; removal transaction conditionally deletes membership and updates count/version. |
| Draw names | Strongly consistent full participant query across all pages | Derangement; one transaction writes at most 99 assignments plus the event update (100 actions), conditioned on membership version and event state. At least two and at most 99 participants, including the host, are required. |
| Read/reveal assignment | Direct event, membership, and assignment keys | Strongly consistent authorization and assignment reads; reveal is conditional and one-way. |
| Find Secret Santa | GSI4, with strong event assignment-partition fallback | Never use strong consistency on a GSI; fallback tolerates delayed GSI propagation without leaking another assignment. |
| Create/list/read notifications | Notification base partition and GSI5 | GSI5 chronological query uses signed, context-bound `LastEvaluatedKey` cursors. Base-table updates use conditional writes; mark-all-read paginates every base-table query page. |
| Dashboard | GSI3 memberships, direct event/member/assignment keys, user wishlist partition, GSI5 latest notification | Strong reads for base-table authorization/assignment decisions. GSI results remain eventually consistent. Wishlist count and event lists paginate through every base-table page. |
| Delete event | Event partition queries and transactional state transition, followed by batched record cleanup | Mark `deleting` before cleanup and reject mutations while set. Automatic recovery/background cleanup is not provided; an operator must manually resume or clean up a stranded event. |

Pagination tokens contain a signed DynamoDB key, expiry, and query context. They
are opaque to clients and scoped to the endpoint, user/event, filters, and limit
where applicable. A cursor must be passed only to the same query scope.

Update requests reject explicit NULL for required values (event name/date/budget,
wishlist title/price/tag/image, profile name, and Boolean notification
settings). Event and wishlist descriptions may be NULL in DynamoDB; their API
responses normalize NULL to an empty string, while profile description remains
nullable in its response.

## Operational notes

- Configure the Lambda role for the two tables and five GSIs; this repository
  does not create or modify AWS resources.
- Create GSIs with the exact key names and types above before enabling the
  related service paths.
- DynamoDB strongly consistent reads are used only on base tables. GSI queries
  must remain eventually consistent.
- Transaction cancellation, validation, conditional-write, and throughput
  failures are translated to application-level errors; transaction cancellation
  reasons are examined before classifying a failure as a concurrency conflict.
