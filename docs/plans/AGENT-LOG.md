# Agent log

## 2026-11-29

Branch `agent/north-star`. Not pushed.

Commit: `5949efe0cfae40739639fcf76aa0605140c3b652`.

Workstream 3, the part that does not need the owner, a real test case, or a
model. A known alias resolves to the existing node. Exact identifier matches
collapse to one node. Similar names stay candidates. Each merge stores the
method and reason, and unmerge restores the source entity and the links that
moved. The resolution tab shows that reason and an undo.

Not scored against the B-SMILE key. Score stays 4. Not 10/10. No invented
claims. No `npx shadcn init`. No retheme.

Checks: `uv run --extra dev pytest -q` — exit 0, 87 passed, 1 xfailed.
`ruff check app tests alembic` clean. `apps/web` `tsc --noEmit --pretty false --incremental false` — exit 0, no diagnostics.

## 2026-11-23, coordinator (Claude), B-SMILE case

Branch `agent/north-star`. Workstream 1: a real test case. **Scoring point: real test case with answer key (1). Score 3 -> 4.**

The owner chose this case: their own citizen audit of Bengaluru's B-SMILE elevated corridors (Rev. 2, 10 Oct 2026).
The project reports on data.opencity.in sit behind a human-verification check, so the owner chose a news-only
first edition.

- `apps/api/tests/cases/bsmile/`: 9 short excerpts from public news (2023 to 2026); an answer key of 23 entities,
  9 relationships, 9 amounts, 7 contradictions (4 genuine, 3 benign), 2 resolution cases, and a map of the audit's
  16 flags (3 covered, 1 partial, 12 need the project reports); `scoring.py`; and a README.
- `apps/api/tests/test_case_bsmile.py`:
  - The key's quotes are exact slices, and its references resolve.
  - The scorer counts what it is given (a self-test, so a zero is real).
  - The case is scored, with 0 unverified spans.
  - `test_bsmile_meets_targets` is a strict xfail until workstream 2.

Baseline score:
- 0 of 23 entities, 0 of 9 relationships, 0 of 9 amounts, 0 of 4 genuine contradictions.
- 0 false high-severity conflicts, 0 unverified spans.

The seven sentence patterns in `graph_extract.py` do not occur in real news. Targets are in `scoring.TARGETS`:
- entities 0.80, relationships 0.60, amounts 0.80;
- 3 of 4 genuine contradictions;
- 0 false high-severity conflicts, 0 unverified spans.

Checks: `uv run pytest`: 84 passed, 1 xfailed (was 79 passed). `ruff check` and `ruff format` are clean on the new files.

Next (Grok, workstream 2):
- Model-based extraction with verified spans, plus a local option.
- Make `test_bsmile_meets_targets` pass without touching the key or the targets.
- C1 ("awarded" vs "no letters of acceptance") is the one the owner's own audit got wrong in Rev. 1.

Needs the owner: the project reports and tenders from OpenCity for a second edition (flags 4 to 15).


## 2026-11-23

Branch `agent/north-star`. Not pushed.

Commit: `58e85c6a2c6982de38dc5c2af7424babb95f3a89`.

Workspace honesty only. No retheme, no new fonts, no API change. Cream tokens
unchanged: `#f7f7f4`, `#26251e`, `#f54e00`.

Claim rows show the quoted span and page instead of a raw evidence id. Missing
or zero confidence is "Not scored" or 0%, not 100%. An ungrounded edge is not
success green. Empty contradiction and resolution results say not checked yet,
or that extraction has not run; they are not a green clearance. Residual wealth
above zero is ink, not error red. Merge asks before deleting the source entity.
No undo was added. The report still uses `strict=false`, and the copy does not
say verified, 100% grounded, or legal audit. The dossier table waits for the
list. Extract is not offered when no documents are stored.

No invented findings, CVE ids, or investigation facts. No `npx shadcn init`.
No new packages.

Checks, from `apps/web`: `./node_modules/.bin/tsc --noEmit --pretty false --incremental false` — exit 0, no diagnostics.
`./node_modules/.bin/next build` — exit 0. Compiled successfully. 4 static pages.
`/` 3.23 kB. `/investigations/[id]` 7.84 kB. No test script in `apps/web`.
Tests not run. No API change, so `pytest` and `ruff` were not run. Desktop
browser was not connected. Screen not viewed. Not verified.

## 2026-11-23

Branch `agent/north-star`. Not pushed.

Commit: `b9cca4b170871b8b3ad1746f0ad1ff0499ad3a2a`.

Home list only. When the investigation table enters view, dossier rows fade in
in order (220ms, 36ms stagger). The case count runs once from 0 to the loaded
length. The heading is unchanged. No scramble, no decorative text effect.
`prefers-reduced-motion: reduce` shows the rows and the final count immediately.
Tokens unchanged: cream `#f7f7f4`, ink `#26251e`, selection `#f54e00`.

Motion Primitives LICENSE is MIT (`ibelick/motion-primitives`). Magic UI
LICENSE is MIT. Neither was installed. `npx shadcn init` would overwrite
styles. No shadcn, Magic UI, or Motion Primitives packages added. No API change.
No invented findings, CVE ids, or investigation facts.

Checks, from `apps/web`: `./node_modules/.bin/tsc --noEmit --pretty false --incremental false` — exit 0, no diagnostics.
`./node_modules/.bin/next build` — exit 0. Compiled successfully. 4 static pages.
`/` 3.12 kB. No test script in `apps/web`. Tests not run. Screen not viewed.
Not verified.

## 2026-11-18

Branch `agent/north-star`, created from `main` at `fe8bcfa`. Not pushed.

Commit: `d97cf469a8437e97583d1f3794e9cce413fc33db`.

Workstream 0 is not done. The legacy branches need the owner, and making
GitHub equal local would be a push.

Workstream 2, span check only. A quote is stored only when `verified_span`
finds it as an exact slice. The fixture text supports 7 claims, not the
spec's 10, and it does not contain 2 contradictions. Those counts were not
padded. Not a scoring point. Score stays 3.

Checks: `uv run --extra dev pytest -q` — 79 passed, 0 failed. `ruff check`
clean. `ruff format --check` fails on untouched `app/database.py`.

Needs the owner: confirm the North Star, choose the real test case and
approve its answer key, choose the extraction model, decide the legacy
branches.
