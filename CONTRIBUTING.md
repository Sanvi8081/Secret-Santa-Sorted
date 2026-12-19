# Contributing

## Branch responsibilities

- `main`: Stable, reviewed code only.
- `frontend`: React/Vite frontend work. All frontend changes stay on this branch.
- `backend`: FastAPI, PostgreSQL, and backend AWS integration work.

Do not modify another developer's branch or backend application files as part of frontend work.

## Git workflow

1. Start from the current `frontend` branch.
2. Pull or synchronize before beginning work when appropriate.
3. Make focused changes within the assigned area.
4. Run the relevant checks locally.
5. Commit only after review of the staged diff.
6. Open a pull request into the appropriate target branch.

Do not force-push shared branches. Do not commit directly to `main`.

## Commit messages

Use concise imperative messages with a clear scope, for example:

```text
feat(frontend): add event list shell
fix(frontend): handle API loading state
docs: update frontend setup instructions
chore: refresh lint configuration
```

## Pull requests and code review

Pull requests should describe the purpose, scope, validation performed, and any follow-up work. Include screenshots only when visual behavior changes. At least one teammate must review the diff, and required checks must pass before merging.

## Environment security

- Never commit `.env` files, credentials, tokens, private keys, or database secrets.
- Commit `.env.example` only with safe placeholders.
- Never place AWS access keys or Cognito client secrets in browser-exposed `VITE_*` variables.
- Keep `node_modules`, build output, logs, and temporary files untracked.
- Review `git diff --cached` before every commit.
