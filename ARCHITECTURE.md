# Architecture

Modular monolith. One process family, clear module boundaries, no microservices.

```
Browser
  → Next.js (apps/web)        :3000
  → FastAPI (apps/api)        :8000
  → PostgreSQL + pgvector
  → Redis
  → Local object storage (data/objects)
  → Workers (later phases)
```

## Canonical data flow

```
RAW SOURCE → DOCUMENT → EXTRACTED EVIDENCE → CLAIM
  → ENTITY / RELATIONSHIP / EVENT → VALIDATION → FINDING → REPORT
```

LLM output is stored as `MODEL_OBSERVATION` until grounded against evidence. It is never the source of truth.

## Domain split

- **Investigation** is the workspace (Aleph collection analogue).
- **Entities** are schema-typed nodes inspired by FollowTheMoney (`Person`, `Organization`, `Company`, `Property`, `Asset`, …) but owned by this repo.
- **Claims** and **Evidence** are first-class. FtM does not model these the way this product does.
- **Relationships** are temporal: `valid_from`, `valid_to`, `observed_at`.
- **Sources** are immutable versions. Content changes create a new version, never an overwrite.

## Persistence

PostgreSQL is the system of record, including graph edges. No Neo4j, OpenSearch, or S3 until a measured need exists.

## Jobs

Redis is required for readiness. Dramatiq workers land in later phases. Missing optional API keys disable connectors; they do not crash startup.

## Packages

`packages/` is reserved for extractable libraries. Phase 1–2 domain code lives in `apps/api/app` to avoid a premature package split.
