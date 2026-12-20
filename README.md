# 🎄 Secret Santa, Sorted

> **A complete, guided Secret Santa exchange — from invitation to reveal.**

[![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=white)](https://react.dev/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.168-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![AWS](https://img.shields.io/badge/AWS-Cognito%20%7C%20Lambda%20%7C%20API%20Gateway%20%7C%20DynamoDB-FF9900?logo=amazonaws&logoColor=white)](https://aws.amazon.com/)

**200OK AWS Winter Hacks · Team Beyond Bits**

## Overview

**Secret Santa, Sorted** is a full-stack exchange organizer that brings event creation, invitations, wishlists, name drawing, assignment reveals, notifications, and exchange progress into one experience. It replaces scattered chats and manual spreadsheets with a guided workflow for hosts and participants. The frontend is React/Vite, while FastAPI, Cognito, API Gateway, Lambda/Mangum, and DynamoDB provide the identity, API, compute, and persistence layers.

> **AWS status:** the repository contains AWS integration code and deployment guidance, but live AWS deployment has not been verified here.

## Problem & Solution

Secret Santa coordination is usually split across chat threads, calendars, spreadsheets, and manual name draws. That creates unclear next steps, accidental self-assignment, lost wishlists, and exposed assignment data.

**Our solution:** one application that gives hosts a clear exchange lifecycle, lets participants join and maintain wishlists, performs server-side draws, controls assignment visibility, and uses a dashboard to show each user's next step.

## Key Features

- 🔐 Cognito sign-up, verification, sign-in, password reset, logout, and protected routes
- 🎁 Create/join exchanges, discover events, manage participants, and share invite codes
- 🎲 Server-side random derangement that prevents self-assignment
- 🔒 Assignment lookup and matched-wishlist access restricted to authorized participants
- 📝 Create, edit, and delete personal wishlist items
- 🔔 Notification list, unread count, and read-state actions
- 🧭 Dashboard journey derived from event, wishlist, and assignment state
- ⚙️ Typed FastAPI contracts, consistent errors, pagination, and DynamoDB conflict handling

## What Makes It Different?

- **The backend owns the rules.** Authorization, host-only draws, participant limits, reveal state, and wishlist access are enforced by FastAPI services—not frontend state.
- **The draw is designed for correctness.** A derangement algorithm prevents self-assignment, and assignment records plus the event state are committed through a DynamoDB transaction.
- **Assignment visibility is explicit.** Participants can read only their own assignment; matched-wishlist access requires a valid assignment for the event.
- **The data model follows access patterns.** DynamoDB entity keys and GSI1–GSI5 support invite lookup, discovery, user events, recipient assignment lookup, and chronological notifications.
- **The dashboard is a real workflow engine.** It derives the current journey step from event and assignment state rather than presenting disconnected pages.
- **AWS is integrated end to end.** Cognito supplies identity claims, API Gateway validates tokens, Lambda runs FastAPI through Mangum, and DynamoDB stores the application domain.

## Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React 19, React DOM, Vite, CSS, Tailwind CSS 4, Lucide |
| Browser auth | AWS Amplify 6 + Amazon Cognito |
| Backend | FastAPI, Pydantic, Uvicorn |
| AWS compute | AWS Lambda + Mangum |
| API | Amazon API Gateway |
| Data | Amazon DynamoDB + Boto3 |
| Tests | Pytest, FastAPI TestClient, HTTPX |

## AWS Architecture

```mermaid
flowchart LR
    U[User]
    FE[React + Vite]
    COG[Amazon Cognito]
    APIG[Amazon API Gateway]
    LAMBDA[AWS Lambda]
    MANGUM[Mangum]
    FAST[FastAPI]
    DDB[(DynamoDB<br/>Users + SecretSantaData)]

    U --> FE
    FE -->|Sign-up / sign-in| COG
    COG -->|ID token| FE
    FE -->|Bearer token + JSON| APIG
    APIG -->|Validate JWT / claims| COG
    APIG -->|AWS_PROXY event| LAMBDA
    LAMBDA --> MANGUM --> FAST
    FAST -->|Boto3 reads / writes / transactions| DDB
```

Amplify obtains the Cognito ID token. The frontend sends it to API Gateway, which validates the JWT and supplies `sub`, `email`, and `name` claims. Mangum adapts the API Gateway event to FastAPI; services enforce authorization before Boto3 accesses DynamoDB.

## Application Screenshots

No screenshots are currently stored in the repository. Add real captures before submission:

| Landing / dashboard | Exchange / reveal |
|---|---|
| `Add landing-page screenshot` | `Add exchange-detail screenshot` |
| `Add dashboard screenshot` | `Add assignment-reveal screenshot` |

## Quick Start

**Prerequisites:** Node.js/npm, Python 3.11+, and a Cognito user pool/app client for full browser authentication.

### Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload --port 8000
```

The API runs at `http://127.0.0.1:8000`; health is `/health`, and local docs are `/docs`.

### Frontend

```powershell
cd frontend
npm install
npm run dev
```

The frontend defaults to `http://127.0.0.1:8000` as its API base. Set `VITE_API_BASE_URL` in `frontend/.env` when using a different backend URL. For local frontend/backend development, set `ALLOW_DEV_AUTH=true` in `backend/.env` and `VITE_DEV_USER_ID=local-user` in `frontend/.env`; never enable dev auth outside local mode. Browser Cognito configuration is read from `frontend/src/aws-config.js`.

## Testing

```powershell
cd backend
python -m pytest -q

cd ../frontend
npm run lint
npm run build
```

- **Backend:** 146 tests passed.
- **Frontend:** ESLint passed and the Vite production build passed.
- The repository has no configured frontend unit/browser test runner or coverage report.

## Team Beyond Bits

Team Beyond Bits built the React/Vite experience, FastAPI and DynamoDB domain services, Cognito authentication flow, Lambda/Mangum adapter, API Gateway integration design, and hackathon documentation.

Individual contributor names are not recorded in the repository metadata.

## Future Scope

- Private-event visibility and invitation controls
- Cognito Post Confirmation provisioning trigger
- Infrastructure-as-code, automated deployment, and operational monitoring
