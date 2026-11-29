# Build plan

Product: **Dharma Kavach**
Spec: `SPEC.md` (originating document named TRACE)
Date: 2026-09-15

## Phase 0 — Inspection (done)

- No existing Dharma Kavach / TRACE application in the workspace
- Target path: `/Users/harshabalakrishnan/Developer/dharma-kavach`
- Runtimes present: Docker, Python 3.12, Node, uv, git
- Docker daemon was not running at inspect time; started Docker.app
- Do not overwrite other projects (KshetraNetra, CheerBud)

## Decisions locked for implementation

1. Modular monolith, not microservices
2. Investigation-centric workspace
3. FollowTheMoney as vocabulary, owned schema (no Aleph fork, no GPL copy)
4. Claims + evidence are first-class tables on top of entities
5. Postgres + pgvector + FTS; graph edges in SQL
6. Dramatiq later (Redis present now); Celery not used
7. No auth / billing / multi-tenant / marketing site
8. CLI name: `kavach`
9. Dense functional UI, not a design-system exercise
10. Golden fixture uses synthetic `Arun Kumar` / `AK Holdings` — no real political-person test data

## Phase order (from spec)

| Phase | Slice | Status |
|---|---|---|
| 0 | Inspect | done |
| 1 | Skeleton: compose, health, ready, migrations, basic UI | done (2026-09-15) |
| 2 | Domain model CRUD | done (2026-09-15) |
| 3 | Evidence ingestion (URL/file, hash, raw store, extract) | done for file/HTML/text + SSRF URL gate; PDF via pypdf |
| 4 | Extraction (entities, claims, evidence spans) | done (rules + golden fixture; LLM JSON later) |
| 5 | Hybrid search | done (2026-09-16) |
| 6 | Entity resolution | done (2026-11-29): aliases resolve; identifier merges are explained and reversible; similar names are not auto-merged |
| 7 | Graph + UI | queued |
| 8 | Research engine | queued |
| 9 | Contradiction engine | queued |
| 10 | Financial engine | queued |
| 11 | Active intelligence | queued |
| 12 | Reporting | queued |
| 13 | Continuous research | queued |

MVP is the 20-step loop in spec §51. Do not declare MVP at Phase 1.

## Phase 1 acceptance

```bash
docker compose up --build
curl localhost:8000/health
curl localhost:8000/ready
# web responds at localhost:3000
```

Also: create/list/open an investigation from the UI.

## Out of scope until named

- Kubernetes, Kafka, Neo4j, OpenSearch, S3
- Credential theft, CAPTCHA bypass, private-account scraping
- Cloud deploy, mobile, billing
