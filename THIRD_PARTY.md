# Third-party licenses

Record licenses before incorporating code. Prefer MIT, Apache-2.0, BSD. Do not copy GPL/AGPL into the core. Source: `docs/research/ontology-and-architecture.md`.

| Project | Role | SPDX | Policy |
|---|---|---|---|
| FollowTheMoney | Ontology vocabulary / optional validator | MIT | Depend as library later. Do not vendor schema YAML as ours. |
| Aleph | Investigation architecture | MIT | Study only. Do not fork the platform. |
| Aleph `ingest-file` | Document ingest worker | AGPL-3.0-or-later | **Do not copy or link.** |
| followthemoney-store | SQL persistence ideas | MIT | Study; implement our own tables. |
| OpenSanctions *code* | Matching / identifiers | MIT | Optional later. |
| OpenSanctions *data* | Watchlists | CC BY-NC 4.0 | Personal/non-commercial only. Do not ship bulk dumps. |
| nomenklatura | Entity resolution | MIT | Optional later. |
| SpiderFoot | Connector module pattern | MIT | Study module shape. |
| Recon-ng | Workspace/module pattern | GPL-3.0 | Study only. Do not copy code. |
| Apache Tika | Broad document extract | Apache-2.0 | Optional sidecar later. |
| PyMuPDF / MuPDF | PDF extract | AGPL-3.0 | **Keep out of core.** Use pypdf / pdfminer.six. |
| OpenCTI CE | Provenance patterns | Apache-2.0 | Study provenance only. |
| Dramatiq | Job queue (planned) | LGPL-3.0-or-later | Depend, do not vendor source. |
| Celery | Not chosen | BSD-3-Clause | Rejected for v1 in favor of Dramatiq. |
| React Flow | Graph UI (planned) | MIT | Phase 7. |
| pgvector | Embeddings in Postgres | PostgreSQL License | Depend via image. |
| pypdf | PDF text extract | BSD-3-Clause | Depend. Replaces AGPL PyMuPDF. |
| FastAPI, SQLAlchemy, Pydantic, Next.js, React | Runtime | MIT / BSD | Depend. |

Update this file when a dependency is added.
