# 🎄 Secret Santa, Sorted

> **A thoughtful Secret Santa exchange, organized end to end.**

[![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=white)](https://react.dev/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.168-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![AWS](https://img.shields.io/badge/AWS-Cognito%20%7C%20Lambda%20%7C%20API%20Gateway%20%7C%20DynamoDB-FF9900?logo=amazonaws&logoColor=white)](https://aws.amazon.com/)
[![Mangum](https://img.shields.io/badge/Mangum-ASGI%20adapter-4B8BBE)](https://github.com/jordaneremieff/mangum)

**Hackathon:** 200OK AWS Winter Hacks  
**Team:** Beyond Bits

## ⚡ At a glance

| | |
|---|---|
| **What we built** | A complete Secret Santa experience for creating exchanges, inviting participants, managing wishlists, drawing names, revealing assignments, and tracking notifications. |
| **Why it matters** | It replaces scattered chats, spreadsheets, and manual name draws with one clear, guided workflow. |
| **Engineering core** | React 19 + Vite frontend, FastAPI backend, Cognito authentication, Mangum/Lambda compatibility, and DynamoDB-backed domain logic. |
| **AWS status** | The repository contains the AWS integration code and deployment instructions, but a live AWS deployment has **not been verified in this repository**. |

---

## 🧭 Project overview

**Secret Santa, Sorted** is a full-stack exchange organizer designed around the real lifecycle of a gift exchange:

1. A host creates an exchange and sets the date and budget.
2. Participants join with an invite code.
3. Everyone maintains a personal wishlist.
4. The host draws names.
5. Each participant reveals their assigned recipient and views that person's wishlist.
6. Notifications and a dashboard keep the exchange moving.

The experience is intentionally guided: users see where they are in the exchange, what comes next, and which actions are available to them.

## 🎯 Problem statement

Secret Santa coordination is usually split across group chats, spreadsheets, calendars, and manual name-picking. The process creates predictable friction:

- Hosts struggle to collect participants and keep the exchange state clear.
- Manual draws can accidentally assign someone to themselves.
- Wishlists are often shared in different formats or lost in chat history.
- Participants do not know whether they should wait, add a wishlist, or reveal a match.
- Assignment information is easy to expose when it is managed by a single person.

The problem is not only “who gets whom.” It is coordinating people, preferences, timing, budget, and privacy in one reliable flow.

## 💡 Our solution

Secret Santa, Sorted turns that workflow into a single application:

- **For hosts:** create an exchange, share an invite code, manage participants, and initiate the draw.
- **For participants:** join, maintain a wishlist, see the exchange journey, reveal an assignment, and view the assigned person's ideas.
- **For everyone:** receive exchange notifications and use a dashboard that summarizes the next step.

The backend owns authorization, assignment logic, event rules, and DynamoDB operations. The frontend presents those capabilities through a polished, responsive experience.

---

## ✅ Implemented features

### Authentication and account

- Cognito sign-up, email verification, sign-in, password reset, resend verification code, and logout.
- Browser authentication through AWS Amplify.
- Protected frontend routes and automatic token refresh/retry behavior.
- Profile viewing/editing and notification preference management.

### Exchange lifecycle

- Create an event with name, description, date, and budget.
- Join by invite code.
- Discover public events or view hosting/attending events.
- View event details, participant count, role, status, and invite code.
- Manage participants and remove eligible participants.
- Host-only name drawing.

### Secret Santa assignments

- Server-side random derangement so a participant cannot be assigned to themselves.
- Transactional DynamoDB assignment writes plus event-state update.
- Assignment lookup restricted to the authenticated participant.
- One-way assignment reveal.
- A separate “who is my Secret Santa?” lookup.
- Matched-person wishlist access only after the event has been drawn and the caller has a valid assignment.

### Wishlists and notifications

- Create, edit, list, and delete personal wishlist items.
- Store title, description, price, tag, and a frontend-safe image/emoji value.
- View the matched person's wishlist.
- List notifications, count unread items, mark one as read, and mark all as read.
- Dashboard summary with exchange counts, latest notification, wishlist peek, and journey state.

### Engineering behavior

- FastAPI request/response schemas and consistent error bodies.
- Signed, expiring, context-bound pagination cursors.
- CORS configuration and standard API error handling.
- Strongly consistent base-table reads for authorization-sensitive operations.
- DynamoDB conflict/validation error translation.
- Local development authentication via `X-Dev-User-Id` when explicitly enabled.

## 🚧 Currently under development

- **End-to-end AWS deployment verification:** the code supports Lambda, API Gateway, Cognito, and DynamoDB, but the repository does not contain verified live deployment evidence.
- **Screenshot capture:** polished screenshots are not yet included in the repository.

## 🔮 Future enhancements

The following items are **not implemented** in the current repository:

- Private-event visibility controls.
- A Cognito Post Confirmation trigger for pre-provisioning user profiles.
- Automated deployment, infrastructure-as-code, and operational monitoring.
- Broader frontend test automation and coverage reporting.

---

## ✨ What makes our solution different

- **The server owns the rules.** Event authorization, participant limits, draw validity, assignment reveal, and wishlist access are enforced in FastAPI and DynamoDB—not by frontend state.
- **The draw is engineered for correctness.** The assignment algorithm produces a derangement, and the draw is written transactionally with the event update.
- **The data model follows access patterns.** The DynamoDB design uses entity keys and GSIs for invite lookup, discoverability, user events, recipient assignment lookup, and chronological notifications.
- **The journey is visible.** The dashboard derives the user's next step from event and assignment state instead of presenting a disconnected set of pages.
- **The frontend is a real application, not a mockup.** Authentication, API calls, loading/error states, routing, account settings, and exchange interactions are implemented.
- **AWS is used where it adds value.** Cognito handles identity; API Gateway validates tokens and routes requests; Lambda runs FastAPI; DynamoDB stores domain data.

## 🛠️ Technology stack

| Layer | Technology | Role |
|---|---|---|
| Frontend | React 19, React DOM, Vite | Responsive application UI and hash-based routing |
| Styling | CSS, Tailwind CSS 4, Lucide React | Editorial Christmas visual system and interface icons |
| Browser auth | AWS Amplify 6 | Cognito sign-up, sign-in, verification, reset, and token access |
| Backend | FastAPI, Pydantic, Uvicorn | Typed API contracts, routing, validation, and local server |
| AWS adapter | Mangum | Converts API Gateway events to ASGI requests |
| AWS SDK | Boto3 | DynamoDB resource access |
| Data | Amazon DynamoDB | Users, events, participants, assignments, wishlists, notifications |
| Identity | Amazon Cognito | Public browser authentication and JWT identity claims |
| API | Amazon API Gateway | JWT authorizer, route/proxy integration, and request delivery |
| Compute | AWS Lambda | Hosts the FastAPI application through Mangum |
| Tests | Pytest, FastAPI TestClient, HTTPX | API, authentication, service, pagination, and Lambda handler tests |

---

## ☁️ AWS architecture

> **Implementation status:** this diagram describes the integration shape implemented in the repository. It does **not** assert that the live AWS resources are deployed or verified.

```mermaid
flowchart LR
    U[User]
    FE[React + Vite frontend]
    COG[Amazon Cognito<br/>User Pool]
    APIG[Amazon API Gateway<br/>REST or HTTP API]
    LAMBDA[AWS Lambda<br/>Python]
    MANGUM[Mangum]
    FAST[FastAPI application]
    DDB[(Amazon DynamoDB<br/>Users + SecretSantaData)]

    U --> FE
    FE -->|Amplify sign-up, sign-in,<br/>verification, reset| COG
    COG -->|ID token| FE
    FE -->|Bearer ID token + JSON request| APIG
    APIG -->|JWT authorizer validates token<br/>and supplies claims| COG
    APIG -->|AWS_PROXY event| LAMBDA
    LAMBDA --> MANGUM
    MANGUM --> FAST
    FAST -->|Boto3, strongly consistent<br/>authorization reads + transactions| DDB
```

### Request flow

1. Amplify communicates with Cognito for account and password flows.
2. The frontend obtains the Cognito ID token.
3. The frontend sends the token as `Authorization: Bearer ...` to the configured API base URL.
4. API Gateway validates the JWT and passes Cognito claims to the Lambda event.
5. Mangum translates the API Gateway event into an ASGI request.
6. FastAPI reads `sub`, `email`, and `name` claims from `requestContext.authorizer`.
7. Service functions enforce ownership and event rules before accessing DynamoDB.
8. DynamoDB persists the domain data and supports the application's query patterns.

## 🔄 Application workflow

```mermaid
flowchart TD
    A[Landing page] --> B[Sign up / log in]
    B --> C[Email verification if required]
    C --> D[Dashboard]
    D --> E{Create or join?}
    E -->|Create| F[Set name, date, budget]
    E -->|Join| G[Enter invite code]
    F --> H[Share invite code]
    G --> H
    H --> I[Add wishlist items]
    I --> J[Host draws names]
    J --> K[Assignment-ready notifications]
    K --> L[Reveal assignment]
    L --> M[View matched person's wishlist]
    M --> N[Gift exchange]
    D --> O[Profile, settings, notifications]
```

---

## 🖼️ Project screenshots

Screenshots are not yet available in the repository. Add final captures here before submission:

| Landing page | Dashboard | Event detail |
|---|---|---|
| `Add landing-page screenshot` | `Add dashboard screenshot` | `Add event-detail screenshot` |

| Assignment reveal | Wishlist | Notifications |
|---|---|---|
| `Add reveal screenshot` | `Add wishlist screenshot` | `Add notifications screenshot` |

> Keep screenshots real, current, and free of personal or credential data.

## 📁 Project structure

```text
Secret-Santa-Sorted/
├── backend/
│   ├── app/
│   │   ├── api/routes/       # Health, dashboard, user, event, wishlist,
│   │   │                    # participant, assignment, notification routes
│   │   ├── core/            # Auth and domain exception handling
│   │   ├── db/              # Boto3/DynamoDB client and pagination helpers
│   │   ├── schemas/         # Pydantic request/response contracts
│   │   ├── services/        # DynamoDB-backed business logic
│   │   ├── config.py        # Environment settings
│   │   └── main.py          # FastAPI application
│   ├── docs/                # API contract
│   ├── scripts/             # Lambda packaging script
│   ├── tests/               # API, service, config, health, and Lambda tests
│   ├── lambda_handler.py    # Mangum entry point
│   └── requirements*.txt
├── frontend/
│   ├── public/
│   └── src/
│       ├── assets/
│       ├── components/      # App shell, landing, journey, and UI components
│       ├── services/        # Cognito auth and REST API client
│       ├── styles/
│       ├── App.jsx          # Routes and application pages
│       ├── aws-config.js    # Browser Cognito configuration
│       └── main.jsx
├── docs/
│   ├── aws-console-setup.md
│   ├── database-design.md
│   └── implementation-decisions.md
├── CONTRIBUTING.md
└── README.md
```

---

## 🚀 Getting started

### Prerequisites

- Node.js and npm
- Python 3.11 or newer for local development
- A Cognito user pool/app client for full authentication, or local dev-auth configuration for API-only testing
- AWS credentials only when testing real DynamoDB/AWS resources

### 1) Start the backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload --port 8000
```

Backend URLs:

- Health: `http://127.0.0.1:8000/health`
- Swagger UI: `http://127.0.0.1:8000/docs`
- OpenAPI: `http://127.0.0.1:8000/openapi.json`

### 2) Start the frontend

```powershell
cd frontend
npm install
npm run dev
```

The Vite development server uses the URL printed by Vite, typically `http://localhost:5173`.

### 3) Connect the frontend to the API

Create or update `frontend/.env`:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

For local API-only development with `ALLOW_DEV_AUTH=true`, also set:

```env
VITE_DEV_USER_ID=local-user
```

The frontend sends `X-Dev-User-Id` only in Vite development mode. Never enable local dev auth outside `ENVIRONMENT=local`.

## 🔐 Environment configuration

### Frontend

The current frontend code reads:

| Variable | Purpose |
|---|---|
| `VITE_API_BASE_URL` | FastAPI base URL; defaults to `http://127.0.0.1:8000` |
| `VITE_DEV_USER_ID` | Optional local development user ID sent as `X-Dev-User-Id` |

Browser Cognito configuration is currently defined in `frontend/src/aws-config.js`. It contains public user-pool and app-client identifiers—not credentials or client secrets.

> The checked-in `frontend/.env.example` also lists Cognito-related `VITE_*` names, but the current code does not consume those names. `aws-config.js` is the active configuration source.

### Backend

| Variable | Purpose |
|---|---|
| `ENVIRONMENT` | `local`, `dev`, or `prod`; defaults to `local` |
| `AWS_REGION` | AWS region; defaults to `ap-south-1` |
| `APP_TABLE_NAME` | Primary application table; defaults to `SecretSantaData` |
| `USERS_TABLE_NAME` | User profile table; defaults to `Users` |
| `CORS_ALLOWED_ORIGINS` | Comma-separated browser origins |
| `API_ROOT_PATH` | Optional API Gateway stage prefix |
| `ALLOW_DEV_AUTH` | Enables `X-Dev-User-Id` only in local mode |
| `PAGINATION_SECRET` | Required outside local mode; use a random value of at least 32 characters |
| `PAGINATION_TOKEN_TTL_SECONDS` | Pagination cursor lifetime; defaults to 900 |
| `APP_NAME`, `APP_VERSION`, `LOG_LEVEL` | Optional application metadata and logging |

Never commit real secrets, AWS access keys, Cognito client secrets, or database credentials.

## 🧪 Testing

### Backend

From `backend/`:

```powershell
python -m pytest -q
```

The current suite contains API route, authentication, configuration, health, service logic, pagination, DynamoDB error, and Mangum/Lambda handler tests. The verified result at the time this README was updated was **146 passed**.

### Frontend

```powershell
npm run lint
npm run build
```

The frontend currently has no test script or configured browser/unit test runner. No coverage report is configured in the repository.

---

## 🧩 AWS implementation

### Amazon Cognito

- Amplify handles browser sign-up, verification, sign-in, reset-password, and sign-out.
- Cognito is the source of the immutable `sub` user identifier.
- API Gateway is responsible for validating the token before FastAPI consumes claims.
- The backend reads REST API `authorizer.claims` or HTTP API `authorizer.jwt.claims`.
- Passwords and tokens are never stored in DynamoDB.

### AWS Lambda and Mangum

- `backend/lambda_handler.py` exports `handler = Mangum(app, lifespan="off")`.
- Mangum adapts API Gateway REST API v1 or HTTP API v2 events to the FastAPI ASGI application.
- The handler setting is `lambda_handler.handler`.
- The repository includes a PowerShell packaging script for a Lambda ZIP.

### Amazon API Gateway

- The code supports both REST API payload format 1.0 and HTTP API payload format 2.0.
- `/health` is public.
- Protected `/api/v1/*` routes are intended to use a Cognito authorizer.
- The backend trusts claims supplied by API Gateway; it does not verify JWT signatures itself.

### Amazon DynamoDB

The application uses:

- `Users` for profile and notification preference records.
- `SecretSantaData` for events, memberships, assignments, wishlists, notifications, and invite reservations.
- GSI1 for invite-code lookup.
- GSI2 for discoverable events ordered by date.
- GSI3 for a user's hosting/attending events.
- GSI4 for recipient-to-giver assignment lookup.
- GSI5 for chronological notifications.

The domain logic uses transactional writes for event creation and name drawing, conditional writes for concurrency protection, and signed keyset pagination. See [database design](docs/database-design.md) for the full key model.

### Deployment status

The repository's backend documentation records a current AWS baseline with a placeholder Lambda package and mock API Gateway responses. The application code is prepared for AWS integration, but this README does **not** claim that the live resources are deployed or verified.

## 👥 Team contributions

**Team Beyond Bits** collaborated across:

| Area | Contribution |
|---|---|
| Frontend experience | Landing page, responsive application shell, routes, authentication screens, dashboard, event flows, wishlist, notifications, and profile/settings UI |
| Backend engineering | FastAPI contracts, auth dependency, domain services, DynamoDB access, error handling, pagination, and assignment logic |
| AWS integration | Cognito browser configuration, API Gateway claim handling, Mangum/Lambda handler, Lambda packaging, and deployment guidance |
| Product and documentation | Exchange journey, technical architecture, database design, API contract, and hackathon presentation |

Individual contributor names are not recorded in the repository metadata.

## 🧾 Assumptions and manual follow-up

- The repository does not contain verified live AWS deployment evidence.
- The frontend's active Cognito configuration is in `src/aws-config.js`; no Cognito client secret is used.
- The existing `frontend/.env.example` lists variables that the current code does not consume. The root README documents the variables the code actually reads.
- `docs/database-design.md` documents GSI1-GSI5. `docs/aws-console-setup.md` currently lists only GSI1-GSI4, so use the database-design document when provisioning.
- Screenshots and individual team-member names must be added manually if they are available.

## 🎁 Conclusion

Secret Santa, Sorted turns a familiar holiday tradition into a guided, technically credible application. It combines a polished React journey with typed FastAPI services, server-side assignment rules, Cognito identity, Lambda/Mangum compatibility, API Gateway claim handling, and DynamoDB access patterns.

The strongest part of the project is not a single feature—it is the complete exchange lifecycle, engineered as a consistent system. The repository is ready for local development and AWS integration work; live cloud deployment remains an explicit verification step rather than an unsupported claim.

---

**Built with care by Team Beyond Bits for 200OK AWS Winter Hacks.**
