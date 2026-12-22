# Dharma Kavach

> Local-first investigation tool that turns documents into a graph of people, companies, assets and money, where every claim points to the exact passage that supports it.

[![CI](https://github.com/harshabala/dharma-kavach/actions/workflows/ci.yml/badge.svg)](https://github.com/harshabala/dharma-kavach/actions/workflows/ci.yml)
![Stack](https://img.shields.io/badge/FastAPI_+_Next.js-black?logo=fastapi)
![License](https://img.shields.io/badge/license-MIT-gray)

<!-- TODO: hero screenshot of the investigation workspace (claim -> quoted passage) in docs/screenshots/ -->

**Evidence first, claims second, inference last.** If you cannot walk
`finding → claim → evidence → document → source`, the system has failed.

Working name in the originating spec: TRACE (Temporal Research, Attribution & Connected
Evidence). This is personal research software for public-source research, not a commercial
SaaS product.

## What it does

- **Ingests documents** (files, text, HTML, PDF, public URLs) as immutable, versioned sources.
- **Extracts entities, claims, relationships, dated events and amounts**, each tied to a quoted
  character span that must be an exact slice of the document text.
- **Lets an investigator explore** the result: search, entity resolution, a temporal graph,
  contradictions between sources, money flows and a cited report.

## Features

| Area | What exists today |
|---|---|
| Investigations | Create, list, update investigations; each is an isolated workspace. |
| Ingestion | File upload (50 MB cap), text/HTML/PDF extraction via `pypdf`, URL ingest behind an SSRF guard (DNS-checked and pinned, no redirects, ports 80/443 only). Same URL with new bytes becomes a new `SourceVersion`, never an overwrite. |
| Extraction | Rule-based (regex) extraction of people, companies and properties, with directorships, ownership, purchases, transfers, registered and reported values, dates and INR crore amounts. A quote is stored only if it is an exact slice of the document. Alleged, reported and observed stay distinct. |
| Domain model | Entities (FollowTheMoney-inspired schemas), sources, documents, evidence, claims, temporal relationships (`valid_from`, `valid_to`, `observed_at`), events, hypotheses. |
| Search | Hybrid lexical + structured search over chunks, entities and claims, with 1-hop graph expansion and evidence grounding. |
| Entity resolution | Candidate pairs (exact identifier such as PAN/CIN, then normalised name), and a merge endpoint. |
| Graph and timeline | Neighbourhood graph up to 5 hops, shortest path, time-sliced relationships, event timeline. |
| Contradictions | Flags value and date conflicts between sources. |
| Money | Financial flows and a net-worth reconciliation that labels unexplained wealth as `UNRECONCILED_RESIDUAL`. |
| Reports | Markdown/HTML report with a citation validator (`/report/validate`; `strict=true` rejects ungrounded statements). |
| Web UI | Next.js workspace: investigations list, ingest, extract, claims with quoted spans, search, resolution, graph, timeline, contradictions, money and report panels. |

These are early, mostly rule-based implementations. See [Status](#status--roadmap) for how far
they are from the goal.

## Quick start

Requires Docker.

```bash
cp .env.example .env          # never commit .env
docker compose up --build
```

| Surface | URL |
|---|---|
| Web | http://localhost:3000 |
| API | http://localhost:8000 |
| API docs | http://localhost:8000/docs |

```bash
curl localhost:8000/health
curl localhost:8000/ready
```

The API has **no authentication** and the compose file publishes its ports on all
interfaces. Run it on your own machine only; see [SECURITY.md](SECURITY.md).

### Development

API tests use an in-memory SQLite database, so they need neither Postgres nor Redis.

```bash
make api-install   # cd apps/api && uv sync --extra dev
make test          # cd apps/api && uv run pytest -q
make lint          # ruff check + format check
make fmt           # ruff format + autofix
make web-install   # cd apps/web && npm install
make migrate       # alembic upgrade head
make doctor        # curl health, ready and web
```

The web app has `npm run dev`, `npm run build` and `npm start`; it has no lint or test
scripts yet.

### Configuration

Variables (see `.env.example`): `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`,
`POSTGRES_HOST`, `POSTGRES_PORT`, `DATABASE_URL`, `REDIS_URL`, `API_HOST`, `API_PORT`,
`CORS_ORIGINS`, `OBJECT_STORAGE_DIR`, and the optional `SEARCH_PROVIDER`, `SEARCH_API_KEY`,
`LLM_PROVIDER`, `LLM_API_KEY`, `EMBEDDING_PROVIDER`, `EMBEDDING_API_KEY`, `BROWSER_ENABLED`,
`OCR_ENABLED`. The app starts without the optional providers (none is wired in yet). A
`sqlite:///` `DATABASE_URL` works for local development and creates tables on start.

## Architecture

A modular monolith: one process family with clear module boundaries.

```mermaid
flowchart LR
    B[Browser] --> W["Next.js web<br/>apps/web :3000"]
    W --> A["FastAPI<br/>apps/api :8000"]
    A --> P[("PostgreSQL + pgvector<br/>system of record, graph edges")]
    A --> R[("Redis<br/>readiness; jobs later")]
    A --> O[("Local object storage<br/>data/objects")]
    A -. "URL ingest via SSRF guard" .-> N((Public web))
```

Canonical data flow:

```mermaid
flowchart LR
    S[Raw source] --> D[Document] --> E[Extracted evidence] --> C[Claim]
    C --> G["Entity / relationship / event"] --> V[Validation] --> F[Finding] --> Rp[Report]
```

LLM output, once a provider exists, is stored as `MODEL_OBSERVATION` until grounded against
evidence. It is never the source of truth. More in [ARCHITECTURE.md](ARCHITECTURE.md) and the
ADRs in [`docs/adr/`](docs/adr/).

```
apps/api/    FastAPI: routers, models, schemas, services, Alembic migrations, tests
apps/web/    Next.js UI (home, investigation workspace)
design/      Design tokens and OpenPencil file generated from the code
docs/        Build plan, ADRs, North Star plan, research notes
tests/       Shared fixtures
```

## Tech stack

| Layer | Choice |
|---|---|
| API | Python 3.12+, FastAPI, SQLAlchemy 2, Alembic, Pydantic, httpx, pypdf |
| Data | PostgreSQL 16 + pgvector, Redis 7, local object storage |
| Web | Next.js 15, React 19, TypeScript, Tailwind CSS |
| Tooling | uv, ruff, pytest, Docker Compose |

## Status / roadmap

Early and honest about it. The North Star ([`docs/plans/2026-11-13-north-star.md`](docs/plans/2026-11-13-north-star.md))
is: *findings an investigator can publish, each traceable to its source passage in one click,
with no finding that the sources do not support.* Its own score for the project is **4/10**.

Done:
- Skeleton, domain model, evidence ingestion with SSRF protection, rule-based extraction with
  verified quote spans, hybrid search.
- First-pass endpoints and UI for resolution, graph, timeline, contradictions, money and reports.
- A real public-document test case, **B-SMILE** (`apps/api/tests/cases/bsmile/`): 9 news
  excerpts and a hand-written answer key. Its baseline score is zero on every measure, with zero
  unverified spans.
- API suite: 84 passed, 1 expected failure (the B-SMILE targets, marked `xfail` until met).

Not done:
- Extraction is pattern matching, not model-based. The golden fixture supports 7 of the
  spec's 10 claims; counts were not padded.
- Extraction does not yet meet the B-SMILE answer key; contradictions, resolution, money and
  reports have not been proven against it.
- No authentication on the API (see [SECURITY.md](SECURITY.md)).
- Research engine, active intelligence and continuous research (spec phases 8, 11, 13) are
  not started. No background workers yet.

Next, in order: model-based extraction with span checking (with a local model option), then
entity resolution and graph, contradiction engine, cited reports, and money, each scored
against the B-SMILE case.

## Docs

| Need | File |
|---|---|
| Master spec | [`SPEC.md`](SPEC.md) |
| Product | [`PRODUCT.md`](PRODUCT.md) |
| Build plan | [`docs/BUILD_PLAN.md`](docs/BUILD_PLAN.md) |
| Architecture | [`ARCHITECTURE.md`](ARCHITECTURE.md) |
| Design / brand | [`DESIGN.md`](DESIGN.md), [`BRAND.md`](BRAND.md), [`design/`](design/) |
| Agent log | [`AGENT_LOG.md`](AGENT_LOG.md) |
| Third-party licenses | [`THIRD_PARTY.md`](THIRD_PARTY.md) |

## License

[MIT](LICENSE) © 2026 Harsha Balakrishnan. Third-party license notes and the policy on
AGPL/GPL projects (studied, not copied) are in [`THIRD_PARTY.md`](THIRD_PARTY.md).
