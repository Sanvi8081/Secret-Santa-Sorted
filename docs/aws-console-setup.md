# AWS Console Setup

No AWS resources are created by the code or tests. Perform these steps manually
after the DynamoDB design is reviewed.

## DynamoDB

In DynamoDB, in region `ap-south-1 (Mumbai)`:

1. Create table `Users`.
   - Partition key `PK` (String).
   - Sort key `SK` (String).
   - Billing mode: On-demand (recommended).

2. Create table `SecretSantaData`.
   - Partition key `PK` (String).
   - Sort key `SK` (String).
   - Billing mode: On-demand (recommended).
   - Create GSI1:
     - Name `GSI1`
     - Partition key `GSI1PK` (String)
     - Sort key `GSI1SK` (String)
   - Create GSI2:
     - Name `GSI2`
     - Partition key `GSI2PK` (String)
     - Sort key `GSI2SK` (String)
   - Create GSI3:
     - Name `GSI3`
     - Partition key `GSI3PK` (String)
     - Sort key `GSI3SK` (String)
   - Create GSI4:
     - Name `GSI4`
     - Partition key `GSI4PK` (String)
     - Sort key `GSI4SK` (String)

Use All projection unless cost or item size requires custom projection.

## Lambda environment variables

Set these environment variables on the Lambda function:

- `ENVIRONMENT=prod`
- `AWS_REGION=ap-south-1`
- `APP_TABLE_NAME=SecretSantaData`
- `USERS_TABLE_NAME=Users`
- `CORS_ALLOWED_ORIGINS=<your deployed frontend origin>`
- `ALLOW_DEV_AUTH=false`
- `PAGINATION_SECRET=<long random secret>`
- `PAGINATION_TOKEN_TTL_SECONDS=900`
- `API_ROOT_PATH=<stage prefix if used, otherwise empty>`

The Lambda execution role needs `dynamodb:GetItem`, `PutItem`, `UpdateItem`,
`DeleteItem`, `Query`, `Scan` if any legacy scan is used, and
`transactWriteItems` on the two tables and their indexes. Prefer a resource ARN
restriction rather than `dynamodb:*`.

## API Gateway and Cognito

1. Configure a Cognito authorizer for the REST API or a JWT authorizer for HTTP
   API routes.
2. Require the authorizer on every `/api/v1/*` route.
3. Keep `/health` public.
4. Ensure the authorizer passes claims in `requestContext.authorizer.claims`
   (REST API) or `requestContext.authorizer.jwt.claims` (HTTP API).
5. Confirm the Cognito token contains `sub`, `email`, and `name` claims as
   available. Existing profile fields are preserved if claims are missing.
6. Do not enable `ALLOW_DEV_AUTH` in any deployed environment.

## Cognito trigger or console choice

No mandatory trigger is required because the API lazily provisions profiles on
the first authenticated request. If pre-provisioning is desired, add a
Post Confirmation Lambda trigger that calls a provisioning endpoint or writes
the profile using the same `USER#<sub>` key and `PROFILE` sort key. Do not store
passwords or tokens in DynamoDB.
