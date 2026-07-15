# Kapruka AI Shopping Concierge

A multilingual, multi-agent shopping concierge built for a Shopping Agent Challenge competition. It turns intent-led requests such as “find a birthday gift for Amma under LKR 20,000” into validated product recommendations, bundles, delivery checks, guest checkout links, and order tracking.

The repository includes a deterministic demo adapter, so the competition scenarios can be run without external credentials. Live commerce operations remain isolated behind the same validated Kapruka MCP gateway.

## Competition context

The project responds to supplied business, solution-intelligence, platform-engineering, delivery, and UI/UX competition materials. Those private working documents are kept locally and intentionally excluded from the public repository. This README describes the current executable implementation.

## Key features

- Natural-language shopping in English, Sinhala, Tamil, Singlish, and Thanglish, with deterministic detection plus optional LLM normalization.
- LangGraph orchestration across 14 specialist agents with parallel context analysis and separate shopping/tracking routes.
- Product discovery, category-aware recommendations, budget optimization, bundle comparison, delivery validation, checkout, and tracking.
- Validated live MCP boundary with configurable tool names, timeouts, bounded retries, and deterministic demo responses.
- Persistent sessions, messages, recommendations, delivery quotes, carts, and agent events in MySQL; SQLite is available for lightweight backend development.
- Short-lived Redis caching for read-only product/category discovery. Delivery, checkout, and tracking always bypass the cache.
- Responsive Next.js interface with persistent cart quantities, agent activity, delivery confirmation, and explicit checkout.
- Structured JSON logs, correlation IDs, rate limiting, prompt-injection checks, security headers, strict schemas, health probes, and graceful dependency degradation.
- Docker images, Compose orchestration, Alembic migrations, backend/frontend tests, linting, lockfiles, and GitHub Actions CI.

## Architecture and workflow

```mermaid
flowchart LR
    U[Customer] --> W[Next.js web app]
    W --> A[FastAPI API]
    A --> G[LangGraph orchestrator]
    G --> P[Specialist agents]
    P --> M[MCP gateway]
    M --> K[Kapruka MCP or demo adapter]
    A --> D[(MySQL / SQLite)]
    M --> R[(Redis cache)]
```

For shopping requests, language normalization and orchestration run first. Intent, life-event, cultural, and recipient analysis fan out in parallel, then strategy, discovery, bundling, budget, delivery, personalization, optional checkout, and response composition run in sequence. Tracking requests take a short route directly to the tracking agent. Agents exchange typed state; they do not call one another.

## Technology stack

| Area | Technology |
| --- | --- |
| Frontend | Next.js 15, React 19, TypeScript, Tailwind CSS, TanStack Query, Zustand |
| API | Python 3.11–3.13, FastAPI, Pydantic, Uvicorn |
| Agent orchestration | LangGraph, LangChain |
| Commerce integration | MCP over HTTP/SSE with HTTPX |
| Persistence | SQLAlchemy, Alembic, MySQL; SQLite for lightweight development |
| Cache | Redis |
| Quality | Pytest, Ruff, Vitest, Testing Library, ESLint, GitHub Actions |
| Packaging | uv/pnpm lockfiles, Docker, Docker Compose |

## Prerequisites

For the recommended setup:

- Docker Engine or Docker Desktop with Docker Compose v2.
- At least 4 GB of available memory.

For local development:

- Python 3.11, 3.12, or 3.13.
- Node.js 22 and Corepack.
- `uv` (recommended) or `pip` for Python dependency installation.

## Installation and setup

### Docker Compose (recommended)

1. Clone the repository and enter it.
2. Copy the example environment file:

   ```bash
   cp .env.example .env
   ```

   PowerShell equivalent: `Copy-Item .env.example .env`.

3. Replace `MYSQL_PASSWORD` and `MYSQL_ROOT_PASSWORD` in `.env`. Update the password inside `DATABASE_URL` to match `MYSQL_PASSWORD`. Do not commit `.env`.
4. Start the stack:

   ```bash
   docker compose up --build
   ```

5. Open:

   - Web app: `http://localhost:3000`
   - OpenAPI UI: `http://localhost:8000/docs`
   - Readiness: `http://localhost:8000/health/ready`

The default `MCP_DEMO_MODE=true` and `LLM_ENABLED=false` require no external API credentials.

Run database migrations explicitly for managed environments:

```bash
docker compose run --rm backend alembic upgrade head
```

Development mode also creates missing tables on startup for convenience; Alembic remains the deployment source of truth.

### Local backend

```bash
cd backend
uv sync --frozen --extra dev
```

For a dependency-free local database, set `DATABASE_URL=sqlite+aiosqlite:///./kapruka.db` in the shell, then run:

```bash
uv run uvicorn app.main:app --reload
```

Redis is optional in development: cache failures are logged and requests continue through the underlying MCP gateway.

### Local frontend

```bash
cd frontend
corepack enable
pnpm install --frozen-lockfile
pnpm dev
```

The frontend defaults to `http://localhost:8000/api/v1`. Set `NEXT_PUBLIC_API_URL` before `pnpm build` when the API is hosted elsewhere; public Next.js variables are embedded at build time.

## Environment variables

| Variable | Required | Purpose |
| --- | --- | --- |
| `APP_ENV` | No | `development`, `test`, or `production`. |
| `CORS_ORIGINS` | Production | Comma-separated allowed frontend origins. |
| `LLM_ENABLED` | No | Enables optional provider-backed language normalization. |
| `LLM_PROVIDER`, `LLM_MODEL` | When LLM enabled | Provider/model passed to LangChain. |
| `LLM_API_KEY` | If LLM enabled | Provider API key; startup validation rejects an enabled LLM without one. |
| `MCP_DEMO_MODE` | No | Uses deterministic local commerce responses when `true`. |
| `KAPRUKA_MCP_URL`, `KAPRUKA_MCP_TOKEN` | Live MCP | MCP endpoint and bearer token. Production live mode requires HTTPS and a token. |
| `MCP_TIMEOUT_SECONDS`, `MCP_MAX_RETRIES` | No | Live MCP timeout and bounded transient retries. |
| `MCP_TOOL_*` | Live MCP | Maps domain operations to official MCP tool names. |
| `DATABASE_URL` | Yes | Async SQLAlchemy URL. Compose uses MySQL; local development may use SQLite. |
| `REDIS_URL` | No | Redis URL for discovery caching. |
| `MCP_CACHE_ENABLED` | No | Enables/disables the read-through discovery cache. |
| `PRODUCT_CACHE_TTL_SECONDS` | No | Product-cache TTL, constrained to 15–3600 seconds. |
| `RATE_LIMIT_PER_MINUTE` | No | Per-process, per-client request limit. |
| `NEXT_PUBLIC_API_URL` | Frontend build | Browser-visible API base URL. |

Use [`.env.example`](.env.example) as the canonical key list. Store production values in a platform secrets manager, not in files or image layers.

## Usage

Try these competition scenarios in the concierge:

```text
Amma birthday ekata Rs. 20,000 wage gift ekak Colombo walata yawanna one.
Enakku Jaffna ku tomorrow delivery venum.
We need New Year gifts for 50 employees.
Track order KP123456.
```

Example API request:

```bash
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"session_id":"demo-1","message":"Need flowers sent to Kandy tomorrow","language":"auto"}'
```

Condensed response shape:

```json
{
  "conversation_id": "uuid",
  "response": "I found 1 Kapruka option...",
  "context": {
    "session_id": "demo-1",
    "language": "english",
    "delivery_location": "Kandy",
    "delivery_date": "2026-07-16"
  },
  "recommendations": [{ "id": "KAP-FLOWER-204", "price": 5200 }],
  "bundles": [{ "strategy": "fastest_delivery", "total": 5200 }],
  "delivery_quote": { "available": true, "cost": 650 },
  "agent_events": [{ "label": "Product Agent", "status": "completed" }]
}
```

## Testing and quality checks

Backend:

```bash
cd backend
uv sync --frozen --extra dev
uv run ruff check .
uv run pytest
uv run pytest --cov=app.agents --cov=app.services --cov-fail-under=80
```

Frontend:

```bash
cd frontend
pnpm install --frozen-lockfile
pnpm lint
pnpm test
pnpm build
```

Validate Compose after creating `.env`:

```bash
docker compose config --quiet
```

CI runs backend lint/tests and frontend lint/tests/build on every push and pull request.

## Project structure

```text
.
├── .github/                 # CI, dependency updates, and contribution templates
├── backend/
│   ├── app/
│   │   ├── agents/          # Specialist agent implementations
│   │   ├── api/             # FastAPI routes
│   │   ├── graphs/          # LangGraph workflow
│   │   ├── integrations/    # MCP, LLM, and Redis boundaries
│   │   ├── memory/          # Typed state and repositories
│   │   ├── models/          # SQLAlchemy models
│   │   └── services/        # Application orchestration service
│   ├── migrations/          # Alembic schema history
│   └── tests/               # Backend unit/integration-style tests
├── frontend/
│   ├── app/                 # Next.js App Router pages
│   ├── components/          # Reusable commerce UI
│   ├── features/concierge/  # API client, state, and concierge shell
│   └── tests/               # Frontend component tests
├── .env.example
└── docker-compose.yml
```

## Security

Never commit `.env` files, credentials, tokens, customer data, or production database exports. Checkout only accepts products previously validated in the same session, live payment URLs are restricted to HTTP/S, live MCP calls have bounded timeouts/retries, and API responses carry correlation IDs and defensive headers.

This challenge implementation is guest-first and does not provide user authentication or authorization. Do not expose it to untrusted production traffic until authentication, authorization, distributed rate limiting, and a formal data-retention policy are implemented. See [SECURITY.md](SECURITY.md).

## Known limitations

- Demo mode uses a small deterministic catalogue and simulated delivery, checkout, and tracking data.
- Without an LLM, multilingual handling is heuristic rather than full translation or semantic understanding.
- Guest sessions are identified by client-generated IDs; there is no account authentication, RBAC, or session ownership enforcement.
- The rate limiter is in-process and unsuitable as the sole control across multiple replicas.
- Checkout idempotency is persisted in session state but is not protected by a distributed transaction/lock.
- Redis caching is implemented; ChromaDB, semantic retrieval, long-term recipient memory, and proactive reminders remain target-state features from the competition documents.
- Live MCP compatibility depends on the official server’s tool names and response schemas; these must be validated against challenge credentials.
- The repository history contains a previously committed database credential-like value. Rotate it if it was ever real and rewrite Git history before making the repository public.

## Future improvements

- Add authenticated accounts, session ownership, RBAC, and privacy-aware retention controls.
- Move rate limiting and idempotency coordination to Redis or an API gateway.
- Add ChromaDB-backed product/policy retrieval and consent-based recipient memory.
- Add contract tests against the official Kapruka MCP server and webhook-based order updates.
- Expand multilingual evaluation datasets and provider-backed structured extraction.
- Add end-to-end browser tests, accessibility automation, load tests, and container vulnerability scanning.
- Export OpenTelemetry traces/metrics and create agent/business dashboards.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for setup, quality gates, and pull-request expectations.

## License

Copyright (c) 2026 Project Contributors. All rights reserved. No reuse license is currently granted; see [LICENSE](LICENSE). Replace this notice with an approved open-source license if public reuse is intended.
