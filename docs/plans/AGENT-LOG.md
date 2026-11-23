# Agent log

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
