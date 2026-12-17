# Secret Santa, Sorted — Frontend

The frontend for **Secret Santa, Sorted**, built for the 200OK AWS Winter Hacks hackathon. This project currently contains the React/Vite foundation and development setup; application features will be added incrementally.

## Technology stack

- React and React DOM
- Vite
- JavaScript with JSX
- ESLint
- AWS Cognito configuration through browser-safe Vite environment variables
- FastAPI backend integration through HTTP API calls

## Folder structure

```text
frontend/
├── public/
├── src/
│   ├── assets/
│   ├── components/
│   │   ├── common/
│   │   ├── layout/
│   │   └── auth/
│   ├── pages/
│   ├── services/
│   ├── config/
│   ├── hooks/
│   ├── context/
│   ├── styles/
│   ├── App.jsx
│   ├── main.jsx
│   ├── App.css
│   └── index.css
├── .env
├── .env.example
├── index.html
├── package.json
├── package-lock.json
├── vite.config.js
└── eslint.config.js
```

## Installation

From the repository root:

```bash
cd frontend
npm install
```

## Development commands

```bash
npm run dev
npm run lint
npm run build
npm run preview
```

## Environment variable setup

Copy `.env.example` to `.env` and provide local values. Supported variables are `VITE_APP_NAME`, `VITE_API_BASE_URL`, `VITE_AWS_REGION`, `VITE_COGNITO_USER_POOL_ID`, and `VITE_COGNITO_CLIENT_ID`.

Never add AWS access keys, Cognito client secrets, database credentials, or other private credentials to frontend environment variables. Vite exposes `VITE_*` values to browser code.

## AWS Cognito configuration overview

The frontend will use the Cognito region, user pool ID, and public app client ID for browser authentication configuration. Cognito client secrets must not be used in this frontend. Authentication implementation is intentionally not included yet.

## Backend API integration overview

Frontend service modules will use `VITE_API_BASE_URL` as the base URL for the FastAPI backend. API clients and request handling belong in `src/services/`; backend implementation and database work remain owned by the backend developer.

## Current scope

This repository setup does not yet implement application pages, authentication flows, or backend features.
