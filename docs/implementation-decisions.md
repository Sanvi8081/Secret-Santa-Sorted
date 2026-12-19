# Implementation Decisions

## Assumptions

- Cognito `sub` is immutable and is the only DynamoDB user identifier.
- Event invite codes are 8-character uppercase alphanumeric values.
- Events are discoverable by default because no visibility field exists in the
  API contract. Private events can be represented later without changing keys.
- Hosts cannot leave or be removed.
- Participants cannot be removed or leave after names are drawn.
- Draws require at least two participants and use a random derangement.
- Assignment reveal is one-way and cannot be reset.
- A recipient can see who their Secret Santa is only after that giver reveals
  the assignment.
- `email` is Cognito-owned and is not changed by `PATCH /api/v1/me`.
- Profile `name` and `description` are application profile fields.
- Wishlist `image` is a frontend-safe string (emoji or key), not server validation
  of a URL.
- `budget` and `price` have no currency; the API retains numeric values.
- Discover events are sorted by event date descending. Stored event dates and
  GSI2 sort keys use UTC ISO-8601 with six fractional digits to preserve
  chronological lexicographic ordering.
- Notification settings default to all enabled for newly provisioned users.
- DynamoDB timestamps are ISO-8601 UTC strings.
- The event `membership_version` prevents membership mutations from racing
  with a name draw or event update.
- Events are limited to 99 participants including the host. Join transactions
  enforce the limit using both participant count and membership version, so
  concurrent joins cannot exceed the limit; the draw transaction therefore
  uses at most 100 actions.
- Omitted update fields remain unchanged. Explicit NULL is rejected for
  required update fields; event and wishlist descriptions may be NULL and are
  normalized to empty strings in their API responses.
- Invite codes are reserved with a conditional transaction item before event
  creation is committed, preventing concurrent duplicate reservations.
- Pagination cursors are HMAC-signed and bound to a query context. They expire
  after `PAGINATION_TOKEN_TTL_SECONDS` (default 900 seconds).
- Notifications retain their UUID-based base-table sort key for direct reads;
  chronological listing uses GSI5 (`USER#<sub>` with a fixed-width UTC
  timestamp plus notification ID) and signed DynamoDB key cursors. GSI5 reads
  are eventually consistent, as are all GSI queries.
- Private events are not represented by the public API and are excluded from
  Discover by the existing `public` storage attribute.
- Event deletion marks the event `deleting`, blocks mutations, cleans event
  partition records, and removes metadata plus the invite reservation. If a
  process fails during cleanup, automatic recovery/background cleanup is not
  provided. An operator must inspect the event and manually resume or clean up
  records marked `deleting`; no AWS infrastructure is created or modified by
  this repository.

## Cognito Provisioning

The API provisions a user record lazily on the first authenticated request.
The Cognito authorizer supplies `sub`, `email`, and `name`. Existing profile
fields are not overwritten when the record already exists. Missing claims fall
back to a local display name or an empty email. The backend never stores
passwords or Cognito tokens.

## AWS Configuration Required

No AWS resources are created or modified by this implementation. The operator
must create the Users and SecretSantaData tables and the five GSIs documented
in `docs/database-design.md`, configure the Lambda execution role, and point
the Lambda environment to the table names. The backend defaults `AWS_REGION`
to `ap-south-1` when unset or blank; an explicit region override is supported.
