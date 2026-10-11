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
- `uv run pytest -q`: 42 passed
- `uv run ruff check app tests`: clean

### Defects fixed
- `text/html; charset=utf-8` skipped HTML extract
- Cross-investigation source/entity/evidence attach
- Extracted relationships always OBSERVED; alleged collapsed to REPORTED
- `purchased` stored as `owns`
- URL ingest followed redirects and had no size cap

### Remaining (review, not yet fixed)
- Identifier uniqueness is global (`uq_identifier`) — needs a migration
- Same URL with new bytes still creates a new Source rather than a SourceVersion
- No DNS-pin SSRF (hostname heuristic only)
- Phase 4 is regex, not LLM structured JSON; golden expects 10 claims / 2 contradictions (we have 7 claims, no contradiction engine yet)

### Next task
Phase 5 hybrid search, or identifier uniqueness migration + source versioning if staying on ingest.
