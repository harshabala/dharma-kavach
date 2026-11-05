## 2026-09-16

### Phase
Phase 5 — Hybrid Search (Lexical + Structured + Graph 1-hop expansion + Evidence Grounding).

### Completed
- Search schemas (`SearchResponse`, `SearchResultItem`, `ConnectedEntity`, `EvidenceGrounding`)
- Multi-candidate search engine in `apps/api/app/services/search.py`:
  - Lexical retrieval across document chunks, entities (name, aliases, identifiers), and claims
  - Structured SQL investigation workspace scoping & type/schema/status filters
  - Graph 1-hop relationship traversal enriching matched entities with neighbor nodes
  - Semantic vector search interface with graceful offline/local fallback
  - Evidence grounding linking claim/chunk results back to quoted spans and source documents
- Workspace endpoint: `GET /api/investigations/{id}/search`
- Web UI: Hybrid Retrieval interactive search panel with filters, scores, 1-hop badges, and evidence quotes
- Automated test suite in `apps/api/tests/test_search.py` (7 tests including golden fixture extraction search)

### Tests
- `uv run pytest -q`: 55 passed
- `uv run ruff check .`: clean
- `uv run ruff format --check .`: clean

### Next task
Phase 6 — Entity Resolution.

## 2026-09-15

### Phase
Phase 4 — Extraction (rule-based golden fixture). Code simplified and reviewed.

### Completed
- Golden fixture ingest + `POST /api/investigations/{id}/extract`
- Entities, claims with evidence spans, relationships, dated events, INR crore amounts
- UI Extract button
- Code-simplifier pass on Phase 2–4 files
- Local code review (7 bugs) plus standards/spec axes
- Review fixes: SSRF (no redirects, no single-label/numeric loopback hosts), MIME charset, investigation isolation, alleged vs reported, purchased predicate, event timestamps, capped reads

### Tests
- `uv run pytest -q`: 48 passed
- `uv run ruff check .`: clean
- `uv run ruff format --check .`: clean

### Defects fixed
- `text/html; charset=utf-8` skipped HTML extract
- Cross-investigation source/entity/evidence attach
- Extracted relationships always OBSERVED; alleged collapsed to REPORTED
- `purchased` stored as `owns`
- URL ingest followed redirects and had no size cap
- Scoped entity identifier uniqueness via migration `20260915_0002_scoped_identifier_uniqueness` and `uq_entity_identifier` on `(entity_id, scheme, value, jurisdiction)`
- Same URL with new bytes now appends an incremented `SourceVersion` on the existing `Source` rather than creating duplicate sources
- SSRF strengthened with DNS resolution validation (rejecting loopback, private, link-local, and IPv4-mapped IPv6 ranges) and DNS-pinned connection transport (`PinningSyncBackend`)

### Remaining (review, not yet fixed)
- Phase 4 is regex, not LLM structured JSON; golden expects 10 claims / 2 contradictions (we have 7 claims, no contradiction engine yet)

### Next task
Phase 5 hybrid search (or LLM extraction / contradiction engine).
