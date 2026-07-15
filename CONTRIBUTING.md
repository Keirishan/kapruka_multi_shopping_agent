# Contributing

Thank you for improving the Kapruka AI Shopping Concierge.

## Development workflow

1. Create a focused branch from the current development branch.
2. Copy `.env.example` to `.env`, use demo mode, and never commit real secrets or customer data.
3. Keep domain changes behind the existing service, repository, and MCP boundaries.
4. Add or update tests for behavior changes.
5. Run the relevant quality gates before opening a pull request.

Backend:

```bash
cd backend
uv sync --frozen --extra dev
uv run ruff check .
uv run pytest --cov=app.agents --cov=app.services --cov-fail-under=80
```

Frontend:

```bash
cd frontend
corepack enable
pnpm install --frozen-lockfile
pnpm lint
pnpm test
pnpm build
```

## Pull requests

- Explain the user-visible outcome and why the change is needed.
- Keep unrelated refactors separate.
- Update `.env.example` and documentation for configuration changes.
- Update both manifest and lockfile for dependency changes.
- Include screenshots for meaningful UI changes.
- Confirm no generated files, local databases, caches, `.env` files, tokens, or credentials are included.
- Preserve demo mode unless the change explicitly replaces it.

## Code style

Python is formatted and linted by Ruff with a 100-character line length. TypeScript uses the repository ESLint/TypeScript configuration. Prefer typed boundaries, explicit error handling, structured logs, and small components/functions.

## Reporting security issues

Do not open a public issue for a vulnerability or exposed secret. Follow [SECURITY.md](SECURITY.md).
