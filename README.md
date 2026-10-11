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

Modular monolith: Next.js, FastAPI, PostgreSQL + pgvector, Redis, local object storage.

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
