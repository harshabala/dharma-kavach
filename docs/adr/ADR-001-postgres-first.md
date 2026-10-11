# ADR-001 Postgres first

## Status
Accepted

## Decision
PostgreSQL with pgvector is the system of record, including graph edges and full-text search.

## Why
Local reliability, one database to operate, reversible later. Spec forbids Neo4j/OpenSearch until scale requires them.

## Consequences
Graph traversal is application-level SQL. Embeddings wait until Phase 5. Domain types must not leak Postgres graph extensions.
