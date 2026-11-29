# Dharma Kavach: North Star and the road to 10/10

Written 2026-11-13 from a review of `PRODUCT.md`, `SPEC.md`, `AGENT_LOG.md` and the repository.
`SPEC.md` stays the build specification and its phase plan stays the order of construction. This
file sets what the product is for, where it honestly stands, and how to score it.

The owner has not yet described their own complaint about this project, so the North Star below
is proposed and should be confirmed.

Read "Rules for agents" first, then take the first workstream whose "Done when" is not yet true.

## What it is

A local-first investigation tool. It turns documents (registry filings, company records, press
reports, leaks) into a graph of people, companies, assets, money flows and contradictions, in
which every claim points to the exact passage that supports it. Evidence first, claims second,
inference last.

## North Star (proposed)

**Findings an investigator can publish, each traceable to its source passage in one click, with
no finding that the sources do not support.**

## What 10/10 looks like: three scenarios

1. **Documents in, graph out.** Drop in a folder of real filings. Every person, company,
   shareholding, directorship, property and date is extracted with its quoted passage.
2. **Contradictions surfaced.** When two sources disagree (a valuation, a date, who owned what),
   the disagreement is shown as a finding with both passages side by side.
3. **A report that stands up.** Generate a report where every sentence carries a citation, and
   anything inferred is labelled as inference.

## Where it is today (purpose score: 3/10)

True today, per `AGENT_LOG.md`:
- Phases 0 to 4 of the 14 in `SPEC.md`: skeleton, domain model, evidence ingestion with
  protection against fetching internal addresses, and extraction. 48 tests passing.
- A local database fallback for development.

Gaps:
- **Extraction is pattern matching, not model-based.** The golden test expects 10 claims and 2
  contradictions; the code finds 7 claims and has no contradiction engine.
- Phases 5 to 13 are not started: search, entity resolution, graph, research engine,
  contradiction engine, financial engine, active intelligence, reporting, continuous research.
- No interface review has been done; nothing has been tried on real filings.
- The repository has only 8 commits and two legacy branches from an earlier attempt.

## Workstreams, in order

### 0. One clean base
- Decide with the owner whether the two `legacy/` branches hold anything worth keeping, then
  delete or archive them.
- **Done when:** one checkout on `main`, tests and lint green, GitHub equals local.

### 1. A real test case (before more phases)
- Assemble one small real investigation from public documents only: about 15 documents with a
  hand-written answer key of entities, relationships, amounts and known contradictions.
- **Done when:** the answer key exists and the current build is scored against it.
- 2026-11-23 (coordinator): done, news-only edition. The case is in `apps/api/tests/cases/bsmile/` (9 documents and
  an answer key). The baseline score is zero on every measure, with 0 unverified spans. A second edition with the
  project reports needs the owner. Score 3 -> 4.

### 2. Extraction that meets the golden test
- Add model-based structured extraction alongside the patterns, with every extracted item
  required to carry a character span that is checked against the document. An item whose span
  does not match the text is rejected.
- Offer a local model so nothing has to leave the machine.
- **Done when:** the golden test passes and extraction on the real test case reaches agreed
  precision and recall, with zero items lacking a verified span.
- 2026-11-18: a quote is stored only when it is an exact slice of the document text.
  The existing fixture passages support 7 claims, not the spec's 10, and they
  do not contain 2 contradictions. Those counts were not padded. The real test
  case and the model choice still need the owner. Not a scoring point.

### 3. Entity resolution and graph (SPEC phases 6 and 7)
- **Done when:** the same person or company across documents is one node, with every merge
  explained and reversible.
- 2026-11-29: a known alias is one node. An exact identifier match is one node, the method
  and reason are stored, and unmerge restores the source. Similar names are not auto-merged.
  Not scored against the real case. Not a scoring point. Score stays 4.

### 4. Contradiction engine (SPEC phase 9; scenario 2)
- **Done when:** every contradiction in the answer key is found, with both passages shown.

### 5. Search and reporting (SPEC phases 5 and 12; scenario 3)
- **Done when:** a generated report on the real test case has a working citation on every
  sentence and labels every inference.

### 6. Money (SPEC phase 10)
- **Done when:** financial flows in the answer key are reconstructed with amounts, currencies and
  dates tied to passages.

### 7. Feel
- Apply `DESIGN.md` and `BRAND.md`. The core interaction is "claim to source passage in one
  click" and it should be instant.
- **Done when:** the owner accepts a screen recording of scenarios 1 to 3.

### 8. The remaining phases
- Research engine, active intelligence and continuous research (SPEC phases 8, 11, 13) come
  after the above is proven on the real test case.

## Rules for agents

- No claim, relationship or value exists without a verified passage. This is the product; never
  relax it to make a test pass.
- Alleged, reported and observed stay distinct. Never upgrade one to another.
- Real people are named in these documents. Use public documents only for test cases, keep all
  data local, and never state as fact something the sources only allege.
- Do not commit `.env` or any secrets. Follow `AGENTS.md` and the phase discipline in `SPEC.md`.
- `uv run pytest` and `ruff` clean before every commit; log each session in `AGENT_LOG.md`.

## Needs the owner

- Confirming the North Star and who the first real user is.
- Choosing the real test case and writing or approving its answer key.
- The choice of model for extraction.

## Scoring

One point each, ten in all: real test case with answer key (1); golden test passes (1);
extraction meets targets with zero unverified spans (2); entity resolution (1); contradictions
found (1); cited report (2); financial flows (1); owner accepts the feel (1).

Today: 3 for sound foundations (ingestion, provenance model, safety of fetching), with the core
value still ahead.
