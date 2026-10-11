# Dharma Kavach

Local-first investigative intelligence. Evidence first, claims second, inference last.

Working name in the originating spec: TRACE (Temporal Research, Attribution & Connected Evidence). Product name: **Dharma Kavach**.

This is personal research software, not a commercial SaaS product. Public-source research only.

## Runtime

| Surface | URL |
|---|---|
| Web | http://localhost:3000 |
| API | http://localhost:8000 |
| API docs | http://localhost:8000/docs |

```bash
cp .env.example .env
docker compose up --build
```

Then:

```bash
curl localhost:8000/health
curl localhost:8000/ready
```

## Stack

Modular monolith: Next.js (`apps/web`), FastAPI (`apps/api`, Python 3.12+, SQLAlchemy, Alembic), PostgreSQL + pgvector, Redis, local object storage (`data/objects`).

## Development

Common tasks are wrapped in the `Makefile`:

```bash
make up            # docker compose up --build
make down
make logs
make api-install   # cd apps/api && uv sync --extra dev
make web-install   # cd apps/web && npm install
make migrate       # alembic upgrade head
make test          # API tests (uv run pytest -q)
make lint          # ruff check + format check
make fmt           # ruff format + autofix
make doctor        # curl health, ready and web endpoints
```

The web app has `npm run dev`, `npm run build` and `npm start` scripts; it has no lint or test scripts yet.

## Configuration

Copy `.env.example` to `.env` (never commit `.env`). Variable names: `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, `POSTGRES_HOST`, `POSTGRES_PORT`, `DATABASE_URL`, `REDIS_URL`, `API_HOST`, `API_PORT`, `CORS_ORIGINS`, `OBJECT_STORAGE_DIR`, and the optional provider settings `SEARCH_PROVIDER`, `SEARCH_API_KEY`, `LLM_PROVIDER`, `LLM_API_KEY`, `EMBEDDING_PROVIDER`, `EMBEDDING_API_KEY`, `BROWSER_ENABLED`, `OCR_ENABLED`. The app starts without the optional providers.

## Layout

```
apps/api/    FastAPI service: routers, models, schemas, services (ingest, extract, SSRF guard), Alembic migrations, tests
apps/web/    Next.js UI (home, investigation detail)
docs/        Build plan, ADRs, research notes
tests/fixtures/  Shared fixtures
```

## Docs

| Need | File |
|---|---|
| Master spec | `SPEC.md` |
| Build plan | `docs/BUILD_PLAN.md` |
| Architecture | `ARCHITECTURE.md` |
| Agent log | `AGENT_LOG.md` |
| Licenses | `THIRD_PARTY.md` |
| ADRs | `docs/adr/` |

## Principle

If you cannot walk `finding → claim → evidence → document → source`, the system has failed.

## License

No project license is declared. Third-party license notes are in `THIRD_PARTY.md`.
