# Secret Santa, Sorted backend

The backend provides FastAPI routes for users, events, participants, wishlists,
assignments, notifications, and dashboard data. DynamoDB access is implemented
through the AWS SDK and Cognito `sub` values are used as user identifiers.

## Architecture

- `app/main.py` creates the single FastAPI application and registers all API
  routers and middleware.
- `lambda_handler.py` exports `handler = Mangum(app, lifespan="off")`.
- `app/api/routes/` contains the health, dashboard, user, event, participant,
  wishlist, assignment, and notification routes.
- `app/schemas/` contains the Pydantic request and response models.
- `app/services/` contains the DynamoDB-backed business logic.
- `app/db/client.py` creates DynamoDB resources using the AWS default credential
  chain and the configured region/table names.
- `app/core/auth.py` reads Cognito claims supplied by API Gateway. API Gateway
  is responsible for validating the JWT before the application consumes its
  claims.

The Lambda handler setting is `lambda_handler.handler`. The FastAPI entry point
is `app.main:app`; the handler does not create a second application instance.

## Current AWS baseline

- Lambda function: `SecretSantaBackend`
- Runtime: Python 3.13
- Architecture: x86_64
- Current handler: `lambda_function.lambda_handler`
- Current package: a 299-byte placeholder containing `lambda_function.py`
- Current environment names: `APP_TABLE_NAME`, `USERS_TABLE_NAME`
- Existing execution role: DynamoDB access for `Users` and `SecretSantaData`,
  plus CloudWatch Logs access
- Existing REST API: `SecretSantaAPI` (`da3lr8fuwd`)
- Existing Cognito authorizer: `SecretSantaCognitoAuthorizer`
- Current API Gateway integrations: mock responses
- Current API Gateway deployment: no stage

The current Lambda package is not the FastAPI application. The current API
Gateway has no Lambda integration and no Lambda invocation permission.

## Prerequisites

- Python 3.13 is the target AWS Lambda runtime.
- Python 3.11 or newer is sufficient for local development.
- PowerShell 5.1 or newer for the packaging script.
- AWS CLI and AWS credentials are required only for AWS inspection/deployment.

## Create and activate a virtual environment

Run these commands from the repository root.

### PowerShell

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
```

### bash

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
cp .env.example .env
```

## Run locally

From `backend/`:

```powershell
uvicorn app.main:app --reload --port 8000
```

Open:

- Health: http://127.0.0.1:8000/health
- Swagger UI: http://127.0.0.1:8000/docs
- OpenAPI: http://127.0.0.1:8000/openapi.json

## Run tests

From `backend/`:

```powershell
pytest -v
```

## AWS Lambda deployment

The Lambda entry point is `lambda_handler.handler`, which wraps the existing
FastAPI application with Mangum. The Lambda runtime must use Python 3.13.

### Package the application

The packaging script uses pip's platform targeting to download Linux CPython
3.13 wheels, so it can run on Windows without Docker or a local Python 3.13
installation. It creates `lambda.zip` with `lambda_handler.py` and `app/` at
the ZIP root.

From `backend/` on Windows:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\package_lambda.ps1 `
  -Architecture x86_64
```

Use `-Architecture arm64` only if the existing Lambda function uses the ARM64
architecture. The script removes only the generated `.lambda-build/` directory
and `lambda.zip`, installs `requirements.txt`, copies the application, removes
Python caches, and creates the ZIP.

The package excludes `.env`, `.venv`, tests, documentation, Git metadata,
caches, and local build directories. Do not commit `lambda.zip` or
`.lambda-build/`.
The Lambda deployment limit is 50 MB for a direct ZIP upload and 250 MB for the
uncompressed package; check the generated ZIP size before deployment.

### Configure the Lambda

- Handler: `lambda_handler.handler`
- Runtime: Python 3.13
- Architecture: match the existing function architecture
- Execution role: use the existing role and preserve its permissions
- Timeout and memory: preserve existing values unless a measured change is
  required

The application reads these environment variable names:

- `ENVIRONMENT`: use `prod` for the deployed Lambda.
- `APP_NAME`, `APP_VERSION`, `LOG_LEVEL`: optional application metadata/logging
  overrides.
- `AWS_REGION`: AWS region override; the application defaults to `ap-south-1`.
- `APP_TABLE_NAME`: primary application table name.
- `USERS_TABLE_NAME`: users table name.
- `PAGINATION_SECRET`: required outside local mode; use a random value of at
  least 32 characters.
- `PAGINATION_TOKEN_TTL_SECONDS`: pagination token lifetime in seconds.
- `CORS_ALLOWED_ORIGINS`: comma-separated frontend origins.
- `API_ROOT_PATH`: only set when API Gateway stage-prefix handling requires it.
- `ALLOW_DEV_AUTH`: keep `false` outside local mode.

Do not put AWS credentials, Cognito secrets, API keys, or database credentials
in Lambda environment variables. Use the execution role and AWS default
credential chain. Preserve existing environment variable names and values
unless an approved change is required.

### Connect API Gateway

Use the existing regional REST API `SecretSantaAPI` and do not create a duplicate
API. The existing API has mock integrations and no stage. Mangum supports both
REST API payload format 1.0 and HTTP API payload format 2.0; the existing API
uses REST API format 1.0.

Keep `/health` public. Attach the existing Cognito JWT authorizer to protected
`/api/v1/*` routes. The backend reads `requestContext.authorizer.jwt.claims`
from the API Gateway event and uses `sub` as the user ID. It does not verify
JWT signatures itself; API Gateway must validate the token.

Do not invent the API URL, Cognito user-pool details, or frontend origin.
Inspect the existing API Gateway routes, integrations, authorizers, CORS,
stage, and Lambda invocation permission before modifying them.

The proposed integration is to preserve the existing REST API and add/update
proxy resources for `/health` and `/api/v1/{proxy+}`. Protected proxy methods
should use the existing Cognito authorizer and AWS_PROXY integration to
`SecretSantaBackend`. Public health and OPTIONS methods should use no
authorizer. A stage/deployment is required because the existing API has none.
Do not delete existing mock resources as part of the initial integration.

### AWS deployment commands

Read-only inspection:

```powershell
aws sts get-caller-identity --region ap-south-1
aws lambda get-function-configuration `
  --function-name SecretSantaBackend `
  --region ap-south-1 `
  --query "{Runtime:Runtime,Architecture:Architectures[0],Handler:Handler,Role:Role,Timeout:Timeout,MemorySize:MemorySize,CodeSize:CodeSize}"
aws apigateway get-rest-apis --region ap-south-1
aws apigateway get-resources `
  --rest-api-id da3lr8fuwd `
  --region ap-south-1 `
  --embed methods
aws apigateway get-authorizers `
  --rest-api-id da3lr8fuwd `
  --region ap-south-1
aws apigateway get-stages `
  --rest-api-id da3lr8fuwd `
  --region ap-south-1
```

After the proposed changes have been reviewed and approved:

```powershell
aws lambda update-function-code `
  --function-name SecretSantaBackend `
  --zip-file fileb://lambda.zip `
  --region ap-south-1

aws lambda wait function-updated `
  --function-name SecretSantaBackend `
  --region ap-south-1
```

Do not run the update command until the existing Lambda configuration has been
inspected and the changes are explicitly approved.

### Lambda testing

The handler test suite invokes Mangum with REST API v1 and HTTP API v2 events:

```powershell
pytest -v tests/test_lambda_handler.py
```

The tests cover `/health` in both payload formats, invalid-route JSON 404
handling, authentication error JSON 401 handling, and a representative JSON
POST route. Service calls are mocked in the JSON-request test; no DynamoDB
resource is contacted.

For a deployed function, invoke with an API Gateway v2 event only after
deployment and inspect CloudWatch Logs for failures:

```powershell
aws lambda invoke `
  --function-name SecretSantaBackend `
  --region ap-south-1 `
  --cli-binary-format raw-in-base64-out `
  --payload file://tests/lambda_events/health-v2.json `
  response.json
```

The test event file is not required for local handler tests.

## Project structure

```text
backend/
  app/
    api/routes/
    core/
    db/client.py
    config.py
    schemas/
    services/
    main.py
  lambda_handler.py
  scripts/package_lambda.ps1
  tests/
  requirements.txt
  requirements-dev.txt
  .env.example
  .gitignore
  README.md
```

## Known limitations

- DynamoDB table schemas and service behavior remain the teammate-owned
  responsibility. This integration does not invent table keys or access
  patterns.
- A successful Lambda health test proves ASGI/Lambda compatibility only. It
  does not prove DynamoDB access, table permissions, or service behavior.
- AWS inspection/deployment requires configured AWS credentials and permissions
  for STS, Lambda, and API Gateway.
