# Secret Santa, Sorted backend

Milestone 1 provides a FastAPI application with a public `GET /health` endpoint,
safe environment-based settings, CORS, a Mangum Lambda adapter, and a
DynamoDB-ready placeholder.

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

## Project structure

```text
backend/
  app/
    api/routes/health.py
    db/client.py
    config.py
    main.py
  lambda_handler.py
  tests/test_health.py
  requirements.txt
  requirements-dev.txt
  .env.example
  .gitignore
  README.md
```

## Coming next

- DynamoDB integration after the table schema is shared.
- Cognito claim validation at API Gateway or in application code.
- Additional API routes and business modules.
