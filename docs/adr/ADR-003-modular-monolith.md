# ADR-003 Modular monolith

## Status
Accepted

## Decision
One Compose stack: Next.js UI, FastAPI API, Postgres, Redis, local files. Domain code starts inside `apps/api`. `packages/` is reserved, not populated.

## Why
Speed and clarity. Spec forbids Kubernetes/Kafka/service mesh at the start.

## Consequences
Workers join as additional processes sharing the API package, not as separate services with their own databases.
