## 2026-11-29

### Phase
Workstream 3, entity resolution only. Not a model. Not the real-case score. Not a retheme.

### Completed
- A known alias resolves to the existing entity, so a later mention is the same node.
- Exact identifier matches collapse to one node. Similar names stay candidates and are not auto-merged.
- Every merge stores method, reason, reviewer, and a snapshot. Unmerge restores the source entity, its identifier, and the claim pointer.
- The resolution tab shows the recorded reason and an undo. It no longer says the merge cannot be undone.

### Tests
- `uv run --extra dev pytest -q`: exit 0. 87 passed, 1 xfailed (`test_bsmile_meets_targets`). No failures.
- `uv run --extra dev ruff check app tests alembic`: clean.
- `apps/web`: `./node_modules/.bin/tsc --noEmit --pretty false --incremental false`: exit 0, no diagnostics.

### Ruling
- Did not invent claims to reach 10 claims or 2 contradictions. The fixture still supports 7.
- Did not score entity resolution against the B-SMILE answer key. Score stays 4. Not 10/10.
- No `npx shadcn init`. No retheme. No new packages.
- No `Co-Authored-By` trailer. The session instruction says no attribution.
- Not pushed. Left `58e85c6` and `039a3f4` in place.
- Commit: `5949efe0cfae40739639fcf76aa0605140c3b652`.

### Next task
Owner: confirm the North Star, choose the model, decide the legacy branches. Workstream 4's done-when needs the answer key.

## 2026-11-23

### Phase
Workspace honesty only. Not a retheme. Not an API change.

### Completed
- Claim rows show the quoted span and page. They no longer show only an evidence id.
- Missing or zero confidence renders as "Not scored" or 0%, not 100%.
- "0 (Ungrounded)" is not success green.
- Empty contradictions and empty resolution results are not a green clearance before extraction. They say not checked yet, or that extraction has not run.
- Unreconciled residual above zero is ink, not error red.
- Merge asks before deleting the source entity. No undo was added.
- Report still calls `getReport` with `strict=false`. Copy no longer says verified, 100% grounded, or legal audit.
- The dossier table says it is loading until the list returns. It does not say there are no dossiers first.
- Extract is not offered when no documents are stored.
- Cream tokens unchanged: `#f7f7f4`, `#26251e`, `#f54e00`. No new fonts.

### Tests
- `apps/web`: `./node_modules/.bin/tsc --noEmit --pretty false --incremental false` — exit 0, no diagnostics.
- `apps/web`: `./node_modules/.bin/next build` — exit 0. Compiled successfully. 4 static pages. `/` 3.23 kB. `/investigations/[id]` 7.84 kB.
- No test script in `apps/web`. Tests not run.
- No API change. `pytest` and `ruff` were not run.
- Desktop browser was not connected. Screen not viewed. Not verified.

### Ruling
- No `npx shadcn init`. No new packages. No retheme.
- No `Co-Authored-By` trailer. The session instruction says no attribution.
- Not pushed.
- Commit: `58e85c6a2c6982de38dc5c2af7424babb95f3a89`.

### Next task
Owner: confirm the North Star, choose the real test case, choose the model. Legacy branches still need a decision.

## 2026-11-23

### Phase
Home motion only. In-view row order and a one-time case count. Not a data change.

### Completed
- Investigation rows fade in, in order, when the list enters view.
- The case count goes from 0 to the loaded length once. The heading stays "Investigations".
- `prefers-reduced-motion: reduce` shows the rows and the final count immediately.
- Live tokens kept: cream `#f7f7f4`, ink `#26251e`, selection `#f54e00`.

### Tests
- `apps/web`: `./node_modules/.bin/tsc --noEmit --pretty false --incremental false` — exit 0, no diagnostics.
- `apps/web`: `./node_modules/.bin/next build` — exit 0. Compiled successfully. 4 static pages. `/` 3.12 kB.
- No test script in `apps/web`. Tests not run. Screen not viewed. Not verified.

### Ruling
- Motion Primitives LICENSE is MIT (`ibelick/motion-primitives`). Magic UI LICENSE is MIT.
- Neither installed. `npx shadcn init` would overwrite styles. No shadcn, Magic UI, or Motion Primitives packages.
- No `Co-Authored-By` trailer. The session instruction says no attribution.
- Not pushed.
- Commit: `b9cca4b170871b8b3ad1746f0ad1ff0499ad3a2a`.

### Next task
Owner: confirm the North Star, choose the real test case, choose the model. Legacy branches still need a decision.

## 2026-11-18

### Phase
Workstream 2, span check only. Not the golden 10/2 count.

### Completed
- `verified_span` stores a quote only when it is an exact slice of the document text.
- A quote that is not in the text is rejected.
- The fixture passages support 7 claims, not the spec's 10. They do not contain 2 contradictions. Those counts were not padded.

### Tests
- `uv run --extra dev pytest -q`: 79 passed, 0 failed.
- `uv run --extra dev ruff check .`: clean.
- `uv run --extra dev ruff format --check .`: fails on untouched `app/database.py` (missing blank line). Not changed.

### Ruling
- No `Co-Authored-By` trailer. The session instruction says no attribution. `AGENTS.md` asks for one.
- Not pushed. The owner asked to finish locally and upload later.

### Next task
Owner: confirm the North Star, choose the real test case, choose the model. Legacy branches still need a decision.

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
