# 🎄 Secret Santa, Sorted

> **A complete Secret Santa exchange, organized from invitation to reveal.**

**200OK AWS Winter Hacks** · **Team Beyond Bits**

[![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=white)](https://react.dev/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.168-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![AWS](https://img.shields.io/badge/AWS-Cognito%20%7C%20Lambda%20%7C%20API%20Gateway%20%7C%20DynamoDB-FF9900?logo=amazonaws&logoColor=white)](https://aws.amazon.com/)

## Overview

**Secret Santa, Sorted** replaces scattered chats, spreadsheets, and manual name draws with one guided exchange experience. Hosts create events and invite participants; participants join, maintain wishlists, receive notifications, and reveal assignments through a dashboard-driven journey.

The project is a working React/FastAPI application with Cognito authentication, a Mangum-powered Lambda entry point, API Gateway claim handling, and DynamoDB-backed event and assignment logic. Live AWS deployment has **not been verified** in this repository.

## Problem & Solution

Secret Santa coordination breaks down when participant lists, budgets, wishlists, and assignments live in separate places. Manual draws also risk self-assignment and accidental disclosure.

Secret Santa, Sorted puts the full lifecycle in one system: create or join an event, manage participants and wishlists, draw names, reveal a recipient, and view the assigned person's wishlist. The backend owns authorization and exchange rules, while the frontend keeps users oriented with clear next steps.

## Key Features

- **Cognito account flows:** sign-up, email verification, sign-in, password reset, resend code, and logout.
- **Exchange lifecycle:** create events, join with invite codes, discover public events, view hosting/attending events, and manage participants.
- **Secret Santa assignments:** server-side derangement prevents self-assignment; hosts can draw names once.
- **Controlled reveal:** assignment visibility is authorization-controlled and reveal is one-way.
- **Wishlists:** create, edit, delete, and view the matched participant's wishlist.
- **Notifications:** list notifications, count unread items, and mark one or all as read.
- **Dashboard journey:** derives the user's next exchange step from event, wishlist, and assignment state.
- **Responsive UI:** landing page, account flows, event detail, participant management, reveal, profile, settings, and mobile navigation.

## What Makes It Different?

- **Server-owned rules:** FastAPI validates ownership, host permissions, participant limits, event state, and assignment access.
- **Correct name drawing:** a random derangement algorithm guarantees no participant receives themselves.
- **Transactional consistency:** DynamoDB assignment writes and the event-state update are committed in one transaction.
- **Privacy by design:** assignment lookup is restricted to the authenticated participant; a recipient's Secret Santa is exposed only after the giver reveals.
- **Purpose-built DynamoDB model:** GSIs support invite lookup, discoverable events, user memberships, recipient assignment lookup, and chronological notifications.
- **A real end-to-end flow:** authentication, API requests, loading/error states, exchange lifecycle, and dashboard journey are implemented—not just mocked.

## Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React 19, React DOM, Vite |
| UI | CSS, Tailwind CSS 4, Lucide React |
| Authentication | AWS Amplify 6 + Amazon Cognito |
| Backend | FastAPI, Pydantic, Uvicorn |
| AWS adapter | Mangum |
| AWS SDK | Boto3 |
| Data | Amazon DynamoDB |
| Tests | Pytest, FastAPI TestClient, HTTPX |

## AWS Architecture

```mermaid
flowchart LR
    User[User] --> Frontend[React + Vite]
    Frontend -->|Amplify auth flows| Cognito[Amazon Cognito]
    Cognito -->|ID token| Frontend
    Frontend -->|Bearer token + JSON| APIG[Amazon API Gateway]
    APIG -->|JWT authorizer validates token| Cognito
    APIG -->|AWS_PROXY event| Lambda[AWS Lambda]
    Lambda --> Mangum[Mangum]
    Mangum --> FastAPI[FastAPI application]
    FastAPI -->|Boto3 / transactions| DynamoDB[(Amazon DynamoDB)]
```

**Cognito** supplies browser authentication and immutable `sub` identity claims. **API Gateway** validates the JWT and routes protected `/api/v1/*` requests. **Lambda** runs the FastAPI app through **Mangum**, which converts API Gateway events to ASGI requests. **DynamoDB** stores profiles, events, memberships, assignments, wishlists, notifications, and invite reservations.

> This diagram reflects the implemented integration shape. It does not claim that live AWS resources have been deployed and verified.

## Application Screenshots

> Screenshots are not currently included in the repository.

| Landing page | Dashboard | Exchange detail |
|---|---|---|
| _Add final screenshot_ | _Add final screenshot_ | _Add final screenshot_ |

| Assignment reveal | Wishlist | Notifications |
|---|---|---|
| _Add final screenshot_ | _Add final screenshot_ | _Add final screenshot_ |

## Quick Start

### Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload --port 8000
```

Health: `http://127.0.0.1:8000/health`  
Docs: `http://127.0.0.1:8000/docs`

### Frontend

```powershell
cd frontend
npm install
npm run dev
```

Set `VITE_API_BASE_URL` in `frontend/.env`:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

The active browser Cognito configuration is in `frontend/src/aws-config.js`. For local API-only testing, set `ALLOW_DEV_AUTH=true` in `backend/.env` and `VITE_DEV_USER_ID` in `frontend/.env`; the development header is sent only in Vite development mode.

## Testing

```powershell
cd backend
python -m pytest -q
```

- **146 backend tests passed** at the time this README was updated.
- Coverage includes API routes, auth claims, configuration, health, service logic, pagination, DynamoDB errors, and Mangum/Lambda handler behavior.
- Frontend `npm run lint` and `npm run build` passed in the current repository.
- The frontend has no configured browser/unit test runner or coverage report.

## Team Beyond Bits

Built collaboratively across frontend experience, FastAPI/DynamoDB engineering, AWS integration, and hackathon product storytelling.

Individual contributor names are not recorded in the repository metadata.

## Future Scope

- Verify and document a live AWS deployment with API Gateway, Lambda, Cognito, and DynamoDB.
- Add private-event controls and Cognito Post Confirmation profile provisioning.
- Add frontend test automation and operational monitoring.
