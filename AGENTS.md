# Agent Instructions

## Product
- Name: **Dharma Kavach**. Spec file still says TRACE.
- Local-first investigative engine. Not a chatbot. Not SaaS.
- Evidence first, claims second, inference last.

## Session start
1. Read `SPEC.md`
2. Read `AGENT_LOG.md`
3. Inspect git status and recent commits
4. Identify current phase from `docs/BUILD_PLAN.md`
5. Implement the next incomplete slice

## Commands
| Task | Command |
|---|---|
| Start stack | `docker compose up --build` |
| API tests | `cd apps/api && uv run pytest -q` |
| Format API | `cd apps/api && uv run ruff format . && uv run ruff check --fix .` |
| Health | `curl localhost:8000/health` |
| Ready | `curl localhost:8000/ready` |

## External References
| Need | File |
|---|---|
| Spec | `SPEC.md` |
| Architecture | `ARCHITECTURE.md` |
| Build plan | `docs/BUILD_PLAN.md` |
| ADRs | `docs/adr/` |
| Licenses | `THIRD_PARTY.md` |
| Agent log | `AGENT_LOG.md` |

## Key Conventions
- LLM output is never canonical. Store as `MODEL_OBSERVATION`.
- Never overwrite ingested sources; version them.
- Never auto-merge high-risk entities on name similarity.
- Do not bypass CAPTCHA, auth, paywalls, or access controls.
- Do not log secrets. Do not commit `.env`.
- Update `AGENT_LOG.md` after each phase.
- A phase is done only when implemented, tested, exercised, documented.

## Commit Attribution
AI commits MUST include:
```
Co-Authored-By: Grok 4.6 <grok@x.ai>
```
