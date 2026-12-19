# Secret Santa, Sorted backend

The backend provides FastAPI routes for users, events, participants, wishlists,
assignments, notifications, and dashboard data. DynamoDB access is implemented
through the AWS SDK and Cognito `sub` values are used as user identifiers.

## Prerequisites

- Python 3.12 is the target AWS Lambda runtime.
- Python 3.11 is used for local verification on this machine because Python 3.12
  is not installed.
- PowerShell or bash

## Create and activate a virtual environment

Run these commands from the repository root.

### PowerShell

```powershell
cd backend
py -3.12 -m venv .venv
# If Python 3.12 is unavailable, use:
# python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
```

### bash

```bash
cd backend
python3.12 -m venv .venv
# If Python 3.12 is unavailable, use:
# python3 -m venv .venv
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
FastAPI application with Mangum. The Lambda runtime must use Python 3.12,
matching the target runtime documented above.

### Package the application

Build the deployment ZIP on Linux so that any compiled dependencies match the
Lambda runtime. Use the Python 3.12 Lambda-compatible container image or build
on a Linux machine with Python 3.12.

From `backend/`:

```bash
rm -rf package lambda.zip
python3.12 -m pip install --upgrade pip
python3.12 -m pip install --target package -r requirements.txt
cp -r app lambda_handler.py package/
cd package
zip -r ../lambda.zip .
```

The ZIP must contain `lambda_handler.py` and the `app/` directory at its root.
Do not include `.env`, `.venv`, `.pytest_cache`, or build/cache directories.

### Configure the Lambda

- Handler: `lambda_handler.handler`
- Runtime: Python 3.12
- Architecture: x86_64 (or match the architecture used to build the ZIP)
- Execution role: permissions needed by the application, including DynamoDB
  access when the service logic is implemented
- Timeout and memory: choose values appropriate for the API; start with 30
  seconds and 256 MB

Set Lambda environment variables through the Lambda console or infrastructure
as code:

- `ENVIRONMENT=prod`
- `CORS_ALLOWED_ORIGINS=https://your-frontend.example`
- `ALLOW_DEV_AUTH=false`
- `APP_NAME`, `APP_VERSION`, and `LOG_LEVEL` if overriding their defaults
- `AWS_REGION` only if the application needs to override the Lambda region
- `API_ROOT_PATH` only when the API Gateway stage prefix must be included in
  the FastAPI root path

Do not put AWS credentials, Cognito secrets, API keys, or database credentials
in Lambda environment variables. Use the Lambda execution role and AWS-managed
configuration for credentials. The current DynamoDB client uses the default AWS
credential chain and does not require credentials in `.env`.

### Connect API Gateway

Create an API Gateway HTTP API or REST API proxy route that forwards requests
to the Lambda function. Configure the Lambda function as the integration target
and grant API Gateway permission to invoke it. Keep `/health` as a public
route for health checks. Cognito authorizers should be attached to protected
`/api/v1/*` routes; the application reads Cognito JWT claims from the API
Gateway event.

This repository prepares the Lambda handler and packaging configuration only.
Creating the Lambda function, API Gateway, Cognito authorizer, IAM role, or
other AWS resources requires a separate infrastructure deployment step.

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
  tests/test_health.py
  requirements.txt
  requirements-dev.txt
  .env.example
  .gitignore
  README.md
```

## DynamoDB and Cognito setup

See `../docs/database-design.md` and `../docs/implementation-decisions.md`.
The application does not create AWS resources. Configure the two table names and
region through environment variables, and configure API Gateway to pass Cognito
claims to the Lambda authorizer event.
