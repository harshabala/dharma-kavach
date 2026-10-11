# Ontology and architecture research note

**Audience:** Dharma Kavach engineers implementing the domain model.  
**Constraint:** reuse *ideas*; do not copy GPL/AGPL source. Own our schema.  
**Date:** 2026-09-15  
**Product:** Dharma Kavach (rebrand from TRACE). Local-first investigative intelligence. Public-source research only.

This note is implementation-facing. Every license claim is taken from the project's LICENSE file or official docs, not blogs.

---

## 0. TRACE / Dharma Kavach non-negotiables (from SPEC.md)

Canonical data flow:

```
RAW SOURCE → DOCUMENT → EXTRACTED EVIDENCE → CLAIM
  → ENTITY / RELATIONSHIP / EVENT → VALIDATION → FINDING → REPORT
```

| Rule | Consequence for the model |
|---|---|
| Evidence before narrative | Reports never write entities. Entities are materialised from claims that cite evidence. |
| Provenance on every assertion | Every property value, claim, and relationship has source + locator + method + time. |
| Epistemic states stay distinct | `OBSERVED`, `REPORTED`, `ALLEGED`, `OFFICIAL_ALLEGATION`, `COURT_FINDING`, `VERIFIED`, `CORROBORATED`, `CONTRADICTED`, `DISPROVED`, `INFERENCE`, `UNKNOWN`. Do not collapse. |
| LLM output is never canonical | LLM extraction is stored as `MODEL_OBSERVATION` until grounded against evidence spans. |
| Temporal relationships | `valid_from`, `valid_to`, `observed_at` on every time-varying edge. |
| Source lineage | `duplicate_of`, `derived_from`. Twenty copies of a wire story are one lineage. |
| Modular monolith | Next.js + FastAPI + Postgres+pgvector + Redis + local object storage. No Neo4j / OpenSearch / K8s in v1. |
| Personal/local, not SaaS | Design for one investigator machine / Docker compose. |

FollowTheMoney (FtM) is the *vocabulary* reference. It does **not** have first-class Claim / Evidence / Hypothesis / Investigation. Those layers sit **on top** of FtM-like entities. See §9–10.

---

## 1. License decision table

| Project | SPDX (from LICENSE / official docs) | Depend? | Fork? | Study only? |
|---|---|---|---|---|
| FollowTheMoney | **MIT** | Yes (library OK) | Allowed, but we own our schema — do not vendor their YAML as ours | Concepts + types |
| Aleph (`alephdata/aleph`) | **MIT** (`LICENSE.txt`) | Optional as a library of ideas; do not run Aleph as our platform | Allowed, **do not** | Architecture |
| Aleph `ingest-file` | **AGPL-3.0-or-later** (as of 3.18.4) | **No** (copyleft + network clause) | **No** | Ingest *patterns* only |
| followthemoney-store | **MIT** | Optional; we will reimplement in Postgres | Allowed, unnecessary | SQL fragment pattern |
| OpenSanctions *code* (`opensanctions`, `nomenklatura`, `yente`) | **MIT** | Yes for matching libraries if we want | Allowed | ER + IDs |
| OpenSanctions *data* | **CC BY-NC 4.0** | Non-commercial use only; do not ship bulk data as a product | N/A | Schema of exports |
| SpiderFoot | **MIT** | Optional; we will not import the 200 modules | Allowed | Connector bus |
| Recon-ng + marketplace | **GPL-3.0** | **No** | **No** | Module *shape* only |
| Apache Tika | **Apache-2.0** | Yes (sidecar JVM or tika-python) | Allowed | Format coverage |
| PyMuPDF / MuPDF | **AGPL-3.0** (commercial from Artifex) | **No** in core | **No** | Not used |
| OpenCTI CE | **Apache-2.0** | Optional; too cyber-specific | Allowed, do not | Provenance / containers |
| OpenCTI EE | Filigran EE license (not Apache) | **No** | **No** | Ignore EE files |
| Dramatiq | **LGPL-3.0-or-later** ([license.html](https://dramatiq.io/license.html); PyPI classifier LGPLv3+) | Yes as a *dependency* (LGPL allows linking; do not copy source into our tree) | N/A | — |
| Celery | **BSD-3-Clause** | Yes if chosen | N/A | — |
| React Flow (`@xyflow/react`) | **MIT** | Yes | N/A | — |
| Cytoscape.js | **MIT** | Yes | N/A | — |
| pgvector | **PostgreSQL License** (permissive) | Yes | N/A | — |

**Policy for this repo (SPEC §4):** prefer MIT / Apache-2.0 / BSD. Do not copy GPL/AGPL code into core. Prefer depending on a library over vendoring source. Record every dependency in `THIRD_PARTY.md`.

**AGPL myth about Aleph:** the main Aleph application is MIT. The AGPL reputation is accurate for **`ingest-file`** (document ingestion worker), which relicensed to AGPLv3-or-later at 3.18.4. Do not copy or link that code.

---

## 2. FollowTheMoney

**Repos / docs**

- Code: <https://github.com/opensanctions/followthemoney>
- LICENSE: <https://raw.githubusercontent.com/opensanctions/followthemoney/main/LICENSE>
- Docs: <https://followthemoney.tech/docs/>
- Schema explorer: <https://followthemoney.tech/explorer/schemata/>
- Statements: <https://followthemoney.tech/docs/statements/>
- Namespacing: <https://followthemoney.tech/docs/namespace/>
- Property types: <https://followthemoney.tech/explorer/types/>
- Dates: <https://followthemoney.tech/explorer/types/date>
- CLI / streams: <https://followthemoney.tech/docs/cli/>
- Fragments / store: <https://followthemoney.tech/docs/fragments/>
- YAML sources (do not copy): <https://github.com/opensanctions/followthemoney/tree/main/followthemoney/schema>

**License (quote).** SPDX: `MIT`. File header:

> MIT License  
> Copyright (c) 2017-2024 Journalism Development Network, Inc.  
> Copyright (c) 2025 OpenSanctions Datenbanken GmbH  
> Permission is hereby granted, free of charge, … to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software …

`pyproject.toml` classifier: `License :: OSI Approved :: MIT License`.

**Can we depend / fork / only study?**  
We *may* depend on the `followthemoney` PyPI package (validation, type cleaning, namespace HMAC). We *must not* copy their YAML into our repo and pretend it is the Dharma Kavach schema. We own a parallel, smaller ontology inspired by FtM. If we later import FtM JSON for OpenSanctions screening, use the library as an adapter at the boundary.

### 2.1 Entity JSON (the wire format to emulate, not copy)

Official intro example (<https://followthemoney.tech/docs/>):

```json
{
  "id": "1b38214f88d139897bbd13eabde464043d84bbf9",
  "schema": "Person",
  "properties": {
    "name": ["John Doe"],
    "nationality": ["us", "au"],
    "birthDate": ["1982"]
  }
}
```

Rules that matter:

- Three required fields: `id`, `schema`, `properties`.
- **Properties are always multi-valued arrays of strings.** Never a scalar. Never nested JSON (the `json` type is documented as “This was a bad idea.”).
- Graph edges are **not** a separate table: they are either (a) an `entity`-typed property holding another entity’s ID, or (b) an interstitial entity (Ownership, Directorship, Payment) with two-or-more entity references plus attributes.
- **Do not assume Thing = node and Interval = edge.** Official warning: Intervals are not graph edges. `Sanction` links to one thing; customs declarations link to many. FtM YAML comment in `Interval.yaml`: “If you write any code that assumes that Intervals == edges, it will be buggy and wrong.”

Streams: newline-delimited JSON, one entity per line, no pretty-print. Extension `.ijson` / `.ftm`. Writer emits `id` first so Unix `sort` works.

Two in-memory representations (docs):

| Class | Use |
|---|---|
| `ValueEntity` | Flat property lists; dataset membership at entity level. Default. |
| `StatementEntity` | One row per property value with per-value provenance. Required for multi-source merge. |

### 2.2 Core types we care about (from YAML, summarised — do not copy)

Inheritance (conceptual):

```
Thing (abstract, required: name)
  LegalEntity (matchable; name required)
    Person          (matchable; temporal: birthDate → deathDate)
    Organization    (matchable; cannot be owned — charities, SOEs)
      Company       (matchable; also extends Asset — CAN be owned)
  Asset (Thing + Value)
    Vehicle, RealEstate, Security, Contract, Company (via mixin)
  CryptoWallet (Thing + Value; publicKey / address)
  Address (matchable; `full` is type address)
  Document / File (generated; checksum SHA1; parent Folder)
  CourtCase (temporal: fileDate → closeDate)
  Event (Interval + Analyzable + Thing)

Interval (abstract, NOT an edge)
  startDate, endDate, date, proof → Document
  Interest (abstract): role, status
    Ownership (edge owner → asset, directed, caption percentage)
    Directorship (director → organization)
    Membership, Representation, Employment, Succession
  Family (Interval, undirected person ↔ relative)
  Identification (holder + number)
  Payment (Interval + Value; edge payer → beneficiary)
```

**Company vs Organization (do not flatten).** FtM’s distinction is legally useful:

- `Organization`: “incorporated entity that cannot be owned by another (see Company). Charities, foundations or state-owned enterprises.”
- `Company`: “A corporation, usually for profit. … Companies are assets, so they can be owned by other legal entities.” Extends **both** Organization **and** Asset.

**LegalEntity** is the fallback when source data does not say person vs org vs company.

**Edge annotations** (from YAML `edge:` blocks — implement equivalent, do not copy YAML):

| Schema | source | label | target | directed |
|---|---|---|---|---|
| Ownership | owner | owns | asset | true |
| Directorship | director | directs | organization | true |
| Membership | member | belongs to | organization | true |
| Representation | agent | represents | client | true |
| Employment | employee | works for | employer | true |
| Succession | predecessor | precedes | successor | true |
| Family | person | related to | relative | **false** |
| Payment | payer | paid | beneficiary | true |

**Temporal properties.** `Interval` defines:

- `startDate` — “date of issue of a document, or on which a relationship, sanctioned status, occupation, etc. started”
- `endDate` — expiry / ended
- `date` — associated date that is not start or end; prefer start/end when available

Schema-specific `temporalExtent` maps (Person: birth/death; LegalEntity: incorporation/dissolution; Vehicle: build/registration → deregistration; Security: issue → maturity). Dates are ISO-8601 **prefixes**: `2021`, `2021-08`, `2021-08-25`, `2021-08-25T09:26:11` are all valid. UTC only. No week numbers, no ranges.

**Property types to implement ourselves** (from type explorer): `address`, `checksum`, `country`, `date`, `email`, `entity`, `gender`, `identifier`, `language`, `mimetype`, `name`, `number`, `phone`, `string`, `text`, `topic`, `url`. Matchable types (`name`, `identifier`, `country`, `date`, `email`, `phone`, `address`, `entity`) are the ER features.

**Name vs name-parts.** Person `firstName` / `lastName` are type `string`, **not** `name`, so matchers do not collide on “John”. Full name / alias use type `name`. Weak aliases are unmatchable.

**Identifiers.** LegalEntity carries a zoo of registry IDs (LEI, DUNS, INN, OGRN, VAT, registrationNumber, taxNumber, …). Each is type `identifier` with optional `format`. We should store identifiers as `(scheme, value, jurisdiction)` rather than one column per scheme.

**Proof.** `Thing.proof` and `Interval.proof` reverse to a `Document`. This is FtM’s only first-class “evidence pointer,” and it is a whole-document link — not a span.

**What FtM does not have (the TRACE gap):** Claim, Evidence span, Hypothesis, Investigation workspace, epistemic status, source-lineage (`derived_from`), contradiction. `Note` exists but is a document-ish annotation, not a claim.

### 2.3 Statement / dataset model (this is the persistence idea we *should* reuse)

A **statement** is one assertion: entity X has property P = V, with metadata. Official columns (<https://followthemoney.tech/docs/statements/>):

| Column | Meaning |
|---|---|
| `entity_id` | Source-scoped entity ID (often a hash of identifying properties) |
| `canonical_id` | Cluster ID after dedup; aggregation key |
| `prop` | e.g. `Person:birthDate` |
| `prop_type` | `date`, `name`, … |
| `value` | Cleaned string |
| `original_value` | Pre-normalisation (country name vs code) |
| `lang` | ISO 3-letter if known |
| `dataset` | Source dataset name (`us_ofac_sdn`) |
| `origin` | Pipeline phase or source file |
| `schema` | May differ across statements; merged schema is the common descendant, or error |
| `first_seen` / `last_seen` | Pipeline observation timestamps — **not** the fact’s valid time |
| `external` | Suggested addition pending human approval (nomenklatura) |

Aggregation: sort statements by `canonical_id`, fold into one entity. Dedup is “rewrite canonical_id, re-aggregate.” Per-value provenance survives the merge.

**Datasets** (<https://followthemoney.tech/docs/metadata>): unit of provenance, versioning, and access control. Names are `lowercase_underscore` (`us_ofac_sdn`). `ValueEntity.datasets` is entity-level; `StatementEntity` attributes dataset per statement.

**Namespacing** (<https://followthemoney.tech/docs/namespace/>): `entity_id.hmac_sha1(dataset_name, entity_id)`. Stops ID collisions across datasets. Entity-typed properties are rewritten with the same signature. Use when ingesting untrusted third-party FtM; for our own IDs, prefer UUIDs plus a `dataset` column.

### 2.4 Takeaways (implement)

1. Multi-valued string properties; typed cleaners (country → ISO, date prefixes, phones E.164).
2. Interstitial relationship entities with `valid_from` / `valid_to` (our names for FtM `startDate` / `endDate`) plus `observed_at`.
3. Statement table as the source of truth; materialised entity rows are a projection.
4. Company is ownable; Organization is not. Keep LegalEntity as unknown-kind fallback.
5. Matchable vs unmatchable properties; do not match on first names or weak aliases.
6. Identifiers as `(scheme, value)` with format validators, not 40 columns.
7. Do **not** treat Interval as GraphEdge.
8. `first_seen` ≠ `valid_from`. Pipeline time vs world time must be separate columns.

**Do not copy:** YAML schema files, Python cleaners, HMAC namespace code (depend on the library if needed), defaultModel.json.

---

## 3. Aleph

**Repos / docs**

- Code: <https://github.com/alephdata/aleph>
- LICENSE: <https://raw.githubusercontent.com/alephdata/aleph/develop/LICENSE.txt>
- Technical intro: <https://docs.aleph.occrp.org/developers/>
- Installation / storage: <https://docs.aleph.occrp.org/developers/installation/>
- Glossary (collections, fragments): <https://docs.aleph.occrp.org/developers/reference/glossary>
- FtM in Aleph: <https://docs.aleph.occrp.org/developers/followthemoney>
- User: datasets vs investigations: <https://docs.aleph.occrp.org/users/investigations/overview/>
- Ingest worker (AGPL): <https://github.com/alephdata/ingest-file> LICENSE <https://raw.githubusercontent.com/alephdata/ingest-file/main/LICENSE>
- Status: OCCRP is sunsetting community Aleph after Dec 2025 in favour of Aleph Pro. Do not build on a dying fork.

**License (quote).** SPDX: `MIT`. `LICENSE.txt`:

> MIT License  
> Copyright (c) 2014-2015 Friedrich Lindenberg  
> Copyright (c) 2016-2020 Journalism Development Network, Inc.  
> Permission is hereby granted, free of charge, …

**`ingest-file` is a different license.** README: “As of release version 3.18.4 `ingest-file` is licensed under the AGPLv3 or later license. Previous versions were released under the MIT license.” LICENSE file is GNU AGPL v3. **Do not copy, vendor, or dynamically link ingest-file.**

**Can we depend / fork / only study?**  
Study Aleph’s *shapes*. Do not fork the platform (Elasticsearch, RabbitMQ, multi-service compose, OCCRP sunset). Do not use ingest-file. We may read MIT Aleph for collection/ACL patterns.

### 3.1 Architecture (high level, from official docs)

Aleph is “an interactive viewer on top of a search index of Follow the Money entities.” Three persistent stores (installation docs):

1. **Blob / archive** — uploaded files as blobs, keyed by checksum.
2. **SQL** — application data (`ALEPH_DATABASE_URI`: users, sessions, collection metadata) **and** FtM entities (`FTM_STORE_URI`, followthemoney-store). Can be the same Postgres.
3. **Elasticsearch** — full-text of processed documents and entities. **We will not use ES.** Postgres FTS + pgvector replaces this.

Workers: API process + `aleph worker` + `ingest-file` worker. Without a worker, uploads sit unprocessed. That split (API never does heavy ingest) is the pattern we want with Dramatiq.

**Ingest pipeline (study, rewrite):**

```
upload → archive by SHA1 → MIME auction → format ingestor
  → FtM Document entity (bodyText, contentHash, parent Folder)
  → NER mentions (Person/Company/phone/IBAN)
  → write fragments to ftm-store → index ES
```

Ingestor manager `auction()` picks a class by MIME; directory/archive/email expand into child Documents with `parent` Folder. Text is emitted as `indexText` fragments so the canonical document row stays small.

**Collections** (glossary): every entity/file belongs to **exactly one** collection. Two UI types, same storage:

- **Dataset** — published, reusable (sanctions list, company register).
- **Investigation** — workspace for a story; uploads, entity editor, network diagrams, timelines, cross-reference.

**Provenance in Aleph** is coarse: collection membership + `Document` checksum + `proof` links. Not span-level. Cross-reference is name matching of matchable entities against other collections.

**Keys** in spreadsheet mapping: columns that uniquely identify a row so fragments with the same key merge.

### 3.2 Takeaways

1. Split **library datasets** from **investigation workspaces**. Same entity tables; different ACL / UI.
2. Archive files by content hash; entity `content_hash` is the FK to object storage.
3. API process must not parse PDFs. Queue ingest jobs.
4. MIME-dispatch ingestors with Folder parent/child, not a single blob.
5. Mapping “keys” = our `entity_id` ingredients.
6. Do not take Elasticsearch, RabbitMQ, or ingest-file.
7. Aleph has no Claim layer — we add it.

**Do not fork Aleph.** Sunset + ES + AGPL ingest = wrong stack.

---

## 4. followthemoney-store

**Repo:** <https://github.com/alephdata/followthemoney-store>  
**LICENSE:** <https://raw.githubusercontent.com/alephdata/followthemoney-store/main/LICENSE>  
**Schema source:** <https://raw.githubusercontent.com/alephdata/followthemoney-store/main/ftmstore/dataset.py>  
**Docs:** <https://followthemoney.tech/docs/fragments/>

**License (quote).** SPDX: `MIT`.

> Copyright 2019-2020: Journalism Development Network, Inc.  
> Permission is hereby granted, free of charge, …

`setup.py`: `license = "MIT"`.

**Can we depend / fork / only study?**  
MIT, so we *could* depend. For a local Postgres stack we should **reimplement** the idea in our migrations (we need claims, vectors, FTS — ftm-store is a JSON fragment lake). Do not copy the Python.

### 4.1 SQL approach (from `Dataset.table`)

One table per dataset, name `prefix_datasetname`. Columns:

| Column | Type | Notes |
|---|---|---|
| `id` | String, not null | Entity ID |
| `origin` | String, not null | Writer / pipeline stage |
| `fragment` | String, not null | Partial document piece |
| `timestamp` | DateTime | Write time |
| `entity` | JSONB (Postgres) / JSON | FtM dict **without** requiring `id` inside (id is a column) |

Unique constraint: `(id, origin, fragment)`.

Read path: `SELECT … ORDER BY id`, stream, `entity.merge(partial)` while `id` is stable, yield when id changes. That is fragment aggregation.

Postgres upsert is called out as the fast path.

### 4.2 Takeaways

1. Store **fragments / statements**, not only fully merged entities.
2. JSONB is fine for the property bag; typed columns for the things we query (schema, canonical_id, dates).
3. Unique `(entity_id, origin, fragment)` prevents double-ingest.
4. Iterate-by-sorted-id is the merge algorithm if we ever skip statements.
5. Prefer **one statements table for all datasets** plus a `dataset` column (FtM statement model) over one table per dataset (ftm-store). Easier migrations, one FTS index.

---

## 5. OpenSanctions / nomenklatura / yente / fingerprints

**Code (MIT):**

- <https://github.com/opensanctions/opensanctions> LICENSE <https://raw.githubusercontent.com/opensanctions/opensanctions/main/LICENSE>
- <https://github.com/opensanctions/nomenklatura> LICENSE <https://raw.githubusercontent.com/opensanctions/nomenklatura/main/LICENSE>
- <https://github.com/opensanctions/yente>
- Fingerprints (unmaintained; successor is **rigour**): <https://github.com/opensanctions/fingerprints> → <https://opensanctions.github.io/rigour/names/>

**Official docs:**

- Entity JSON: <https://www.opensanctions.org/docs/entities/>
- Identifiers / dedup: <https://www.opensanctions.org/docs/identifiers/>
- Matching API: <https://www.opensanctions.org/docs/api/matching/>
- Search fields: <https://www.opensanctions.org/docs/api/search/>
- Open-source components: <https://www.opensanctions.org/docs/opensource/>
- Data license footer: CC BY-NC 4.0 — <https://creativecommons.org/licenses/by-nc/4.0/>

**License (code, quote).** SPDX: `MIT`. opensanctions LICENSE:

> The MIT License (MIT)  
> Copyright (c) 2023-2026 OpenSanctions Datenbanken GmbH  
> Copyright (c) 2015-2022 Friedrich Lindenberg  
> Copyright (c) 2018-2019 Journalism Development Network, Inc.

nomenklatura LICENSE is the same MIT grant (Lindenberg / OpenSanctions).

**Data is not MIT.** Site: “The data is licensed under the terms of Creative Commons 4.0 Attribution NonCommercial.” Code README: data files CC BY-NC 4.0; some `datasets/` are third-party and unlicensed. Resolver judgements and enrichment graphs are **proprietary assets**, not in the repo (<https://www.opensanctions.org/docs/opensource/>).

**Can we depend / fork / only study?**  
Depend on `nomenklatura` / `rigour` / `yente` **code** if we want. Do not vendor OpenSanctions bulk data into a product. For a personal local tool, CC BY-NC allows non-commercial use of their data as a screening source — treat it as an optional connector with license notice, not as our corpus.

### 5.1 Entity resolution concepts (implement)

**IDs**

- Source ID: `ofac-81717` — dataset prefix + publisher key.
- Canonical ID after merge: `NK-xxxxxx` (random) or Wikidata `Q12345` (persons only; they deliberately do **not** QID-match companies).
- `referents[]`: all IDs that now point at this canonical, including retired NK-IDs. Keep a forwarding table. OpenSanctions expires unused referents after **6 months**; we should not expire investigator-facing IDs.

**Resolver (nomenklatura README):** a graph of `Judgement` edges between entity IDs: same / not-same / undecided. Connected components → canonical ID. Transitive: if A≠B and B=C then A≠C need not be asked. CLI: `xref` (block+score) → `dedupe` (human TUI) → `apply` (rewrite IDs).

**Blocking:** inverted index over name n-grams, identifiers (passport, tax, phone), not O(n²).

**Fingerprints (rigour / old fingerprints README):** simplified comparison key from a name. `"Mr. Sherlock Holmes"` → `"holmes sherlock"`; `"Siemens Aktiengesellschaft"` → `"ag siemens"`. Legal-form normalisation (GmbH, ООО, LLC) is mandatory for org matching. Person names: compare given↔given, family↔family; org types collapse to symbols (`logic-v2`).

**Matching algorithms (yente):** `logic-v1`, `logic-v2` (current “best”), `name-based`, `name-qualified`, `regression-v1`. Prefer deterministic logic over opaque ML for auditability. LLM-assisted merge exists in their pipeline — **for us, LLM suggestions are `MODEL_OBSERVATION`, never auto-merge.**

**Namespaced IDs in yente:** `namespace` flag on custom datasets so two company registers cannot collide; it also **breaks** cross-dataset dedup. Same tradeoff we have.

**Export metadata** we should copy as *fields*, not code: `id`, `schema`, `caption`, `datasets[]`, `referents[]`, `first_seen`, `last_change`, `properties`.

### 5.2 Takeaways

1. Keep `source_id` immutable; `canonical_id` is a pointer that can change; `referents` is the forwarding table.
2. Judgement graph (same / not-same / unknown) with human confirmation. Never silent merge of persons.
3. Block on identifiers **and** name fingerprints; score with typed features (dates, countries, IDs beat names).
4. Normalise legal forms before comparing companies.
5. Auto-merge only on strong identifier equality (same LEI, same passport+DOB). Everything else is a candidate.
6. Wikidata QIDs are useful **person** join keys; do not QID-merge companies.
7. OpenSanctions data = optional screening connector under CC BY-NC, not our system of record.

---

## 6. SpiderFoot

**Repo:** <https://github.com/smicallef/spiderfoot>  
**LICENSE:** <https://raw.githubusercontent.com/smicallef/spiderfoot/master/LICENSE>  
**Modules:** <https://github.com/smicallef/spiderfoot/tree/master/modules>  
**Plugin base:** `spiderfoot/plugin.py`; example module `modules/sfp_whois.py`

**License (quote).** SPDX: `MIT`.

> Copyright 2022 Steve Micallef \<steve@binarypool.com\>  
> Permission is hereby granted, free of charge, …

README badge: `license-MIT`. (Kali packaging text that says “GPL-licensed” is **wrong**; upstream is MIT.)

**Can we depend / fork / only study?**  
MIT, so we could fork. We will **not**: 200 OSINT modules are cyber-recon oriented, noisy, and easy to abuse. Study the **connector architecture only**. Write our own connectors for public registers, news, company filings.

### 6.1 Connector pattern (from module source, described not copied)

Each module is a class with:

- `meta`: name, summary, useCases, categories, dataSource
- `opts` / `optdescs`: user-configurable keys (API tokens)
- `watchedEvents()` → list of input event types
- `producedEvents()` → list of output event types
- `setup(sfc, userOpts)`
- `handleEvent(event)` → emit new `SpiderFootEvent`s

Runtime: publisher/subscriber. Seed `INTERNET_NAME` → DNS module emits `IP_ADDRESS` → WHOIS/Shodan modules fire. Modules never call each other; they only emit typed events.

### 6.2 Takeaways

1. Connectors are files that declare **consumes** / **produces** types; the bus wires them.
2. API keys live in module options, not in code.
3. Every emitted fact is an event with type + data + source module + parent event (lineage).
4. Correlation rules (YAML) sit *above* collection — we already have claims for that.
5. Do not import SpiderFoot’s recon graph into an investigative product. Public-source, purpose-limited connectors only.

---

## 7. Recon-ng

**Repo:** <https://github.com/lanmaster53/recon-ng>  
**LICENSE:** <https://raw.githubusercontent.com/lanmaster53/recon-ng/master/LICENSE> — **GPL-3.0**  
**Marketplace (also GPL-3.0):** <https://github.com/lanmaster53/recon-ng-marketplace>  
**Dev guide:** <https://github.com/lanmaster53/recon-ng/wiki/Development-Guide>  
**Features / marketplace:** <https://github.com/lanmaster53/recon-ng/wiki/Features>

**License (quote).** SPDX: `GPL-3.0-only` (file is GNU GPL v3, 29 June 2007). Marketplace GitHub: “GPL-3.0 license”.

**Can we depend / fork / only study?**  
**Study only.** Do not copy modules, BaseModule, mixins, or marketplace code. Linking GPL into our core would copyleft the application.

### 7.1 Patterns to re-implement (from the wiki, not the code)

- `class Module(BaseModule, …Mixins)` with a `meta` dict: name, author, version, description, dependencies, required_keys, query, options.
- `meta['query']` is SQL against a **workspace SQLite** (`SELECT DISTINCT host FROM hosts …`) — modules pull from tables, write to tables.
- Path convention: `recon/<input-table>-<output-table>/<module>` so the user sees the transform.
- Marketplace is a **separate repo**; core ships with zero modules. That is a good split for us: `packages/connectors` vs engine.
- Workspaces isolate investigations’ harvested tables.

### 7.2 Takeaways

1. Workspace = investigation-scoped harvested tables, not a global OSINT lake.
2. Module metadata + options + required API keys as data.
3. Input-table → output-table naming makes pipelines readable.
4. Core without bundled scrapers; connectors opt-in.
5. **Zero lines of Recon-ng source in this repo.**

---

## 8. Apache Tika vs PyMuPDF (local Python stack)

### Apache Tika

- Code: <https://github.com/apache/tika>
- LICENSE in README: Apache License 2.0, <https://www.apache.org/licenses/LICENSE-2.0>
- SPDX: **Apache-2.0** (plus bundled subcomponent licenses in `LICENSE.txt` — read NOTICE when we vendor the jar).
- Job: detect + extract metadata and text from **1000+** types (PPT, XLS, PDF, EML, RTF, images via Tesseract, etc.).

**Can we depend?** Yes. Best as a **sidecar JVM** (`tika-server`) called from FastAPI workers, not as an in-process Python import if we want to isolate crashes/memory. `tika-python` is a client to that server.

### PyMuPDF

- Code: <https://github.com/pymupdf/PyMuPDF>
- SPDX: **AGPL-3.0** (Artifex commercial alternative). README: “Open source — GNU AGPL v3. Free for open-source projects. Commercial — separate commercial licences available from Artifex.”
- MuPDF itself is AGPL-3.0-or-later.

**Can we depend?** **Not in core.** AGPL network clause is a problem if we ever expose a service; even for personal software, SPEC forbids AGPL in core without an explicit decision. Do not add `pymupdf` to default extras.

### When to use what

| Need | Tool | License |
|---|---|---|
| PDF text + layout, local, permissive | **pypdfium2** (Apache-2.0) or **pypdf** (BSD) | OK in core |
| Office / email / “whatever the user dropped” | **Tika server** sidecar | Apache-2.0 |
| OCR | Tesseract (Apache-2.0) via Tika or `pytesseract` | OK |
| Fast PDF render / tables | PyMuPDF **only** as an optional AGPL extra the user opts into | Isolated |
| DOCX | `python-docx` (MIT) | OK |

Aleph’s ingest-file uses Tika-class coverage plus Tesseract and spaCy — we want the **capability**, not their AGPL worker.

### Takeaways

1. Default PDF path: pypdfium2 → text + page numbers for evidence locators.
2. Tika sidecar for MIME detect + non-PDF formats.
3. Store `content_hash`, `mime`, `page_count`, extracted `plain_text` on Document.
4. Never make PyMuPDF a hard dependency.

---

## 9. OpenCTI

**Repo:** <https://github.com/OpenCTI-Platform/opencti>  
**LICENSE:** <https://raw.githubusercontent.com/OpenCTI-Platform/opencti/master/LICENSE>  
**Docs:** reliability/confidence <https://docs.opencti.io/latest/usage/reliability-confidence/>; containers/reports <https://docs.opencti.io/latest/usage/containers/> and <https://docs.opencti.io/latest/usage/exploring-analysis/>; dedup <https://docs.opencti.io/5.8.X/usage/deduplication/>

**License (quote).** Dual:

> The OpenCTI Community Edition is licensed under the Apache License, Version 2.0 (the "Apache License").  
> The OpenCTI Enterprise Edition is licensed under the OpenCTI Enterprise Edition License.

Files without a header are CE Apache-2.0. EE files have a different header — **do not copy those**.

**Can we depend / fork / only study?**  
CE is Apache-2.0 so we *could* depend. We will **not** adopt STIX 2.1 as our ontology (cyber: malware, TTPs, indicators). Study **provenance / container / confidence** patterns only.

### 9.1 Patterns worth borrowing (conceptual)

1. **Everything hangs off a container (Report).** “Always tying the information back to a report allows the user to identify the source of any piece of information.” STIX `object_refs` on a Report. For us: Evidence and Claims always point at a Source/Document; Findings point at an Investigation.
2. **Author reliability ≠ claim confidence.** Reliability is a property of the *source* (history). Confidence is a property of *this assertion*. Display both. Do not mix.
3. **created_by_ref vs technical creator.** Who asserted vs which connector wrote the row.
4. **external_references:** `{source_name, url, external_id}` on objects — our Source locator.
5. **first_seen / last_seen** as observation window, separate from created/modified.
6. **Dedup update rule:** incoming attributes overwrite only if incoming confidence ≥ existing. Prevents a blog post from clobbering a court filing. **We must layer epistemic status on top of this** (COURT_FINDING is not a confidence integer).
7. **Relationship identity:** type + source + target + start/stop windows (±30 days in their impl). Close to our temporal edges.
8. **Playbooks as STIX bundle pipelines** — analogous to our workers transforming statement batches. Ignore cyber-specific rules.

**Do not take:** STIX malware graph, marking definitions as the ACL model, Elasticsearch+Redis+Rabbit+Minio+Neo-ish store, EE features.

---

## 10. Dharma Kavach owned schema

Inspired by FtM; **not** FtM. Our names, our tables, our JSON. If we later emit FtM for yente, write an exporter.

### 10.1 Layering

```
┌─────────────────────────────────────────────────────────┐
│  Investigation / Hypothesis / Finding / Report          │  work product
├─────────────────────────────────────────────────────────┤
│  Claim  ←  Evidence  ←  Document  ←  Source             │  TRACE layer
│       \     (spans)                                     │  (FtM has none of this)
│        → Relationship / Event assertions                │
├─────────────────────────────────────────────────────────┤
│  Person, Org, Company, Asset, Property,                 │  FtM-like graph
│  FinancialTransaction, Address, Identifier              │  (materialised from claims)
└─────────────────────────────────────────────────────────┘
```

**Rule:** a Person node is a *projection* of accepted claims about a canonical_id. Editing a Person in the UI creates a Claim with method `MANUAL`, not a silent property write.

### 10.2 Shared columns (every persistent assertion)

```
id              uuid PK
canonical_id    uuid NULL          -- cluster after ER; null = unresolved
dataset         text NOT NULL      -- connector or 'investigation:<uuid>'
schema          text NOT NULL
epistemic       text NOT NULL      -- OBSERVED | REPORTED | ALLEGED | …
valid_from      date NULL          -- world time start (FtM startDate)
valid_to        date NULL
observed_at     timestamptz NOT NULL
extracted_at    timestamptz NOT NULL
extractor       text NOT NULL      -- 'manual' | 'tika' | 'model:claude-…'
confidence      smallint NULL      -- 0–100, never a substitute for epistemic
created_by      text               -- user or connector id
```

Dates stored as **text prefixes** (`2019`, `2019-06`) plus optional `tstzrange` for query. Do not coerce `2019` to `2019-01-01`.

### 10.3 Entity types

#### Person

Natural person. Matchable.

Properties (multi-valued unless noted): `name` (matchable), `alias`, `weak_alias` (unmatchable), `given_name` (unmatchable), `family_name` (unmatchable), `birth_date`, `death_date`, `nationality[]`, `citizenship[]`, `identifier[]` (see Identifier), `address_id[]`, `occupation`, `wikidata_qid`.

Temporal extent: birth → death.

Do not store “is a PEP” as a boolean; store a Claim with topic + evidence.

#### Organization

Legal person that is **not ownable** (ministry, NGO, international org, many SOEs). Matchable. `name`, `alias`, `legal_form`, `jurisdiction`, `identifier[]`, `status`, `incorporation_date`, `dissolution_date`.

#### Company

Ownable legal person. Matchable. Extends Organization **and** is a valid Ownership.asset. Extra: `registration_number`, `lei`, `share_capital`, `ticker`.

When source does not distinguish, mint `LegalEntity` (`schema='LegalEntity'`) and specialise later via a Claim.

#### Property

Immovable: land, buildings, apartments. FtM’s RealEstate. Unmatchable by name; match on cadastral / title number + jurisdiction.

`title_number`, `cadastral_code`, `address_id`, `area`, `property_type`, `lat`, `lon`, `encumbrance`.

#### Asset

Catch-all valuable thing: vehicle, vessel, security, bank account, crypto wallet, IP, generic. Prefer a subtype column:

`asset_kind`: `vehicle | vessel | security | bank_account | crypto_wallet | contract | other`

Key identifiers: VIN, IMO, ISIN, IBAN, wallet address. Matchable when an identifier exists.

#### FinancialTransaction

Directed transfer. FtM Payment. **Not** an entity property on Person.

`payer_id`, `beneficiary_id`, `payer_account_id`, `beneficiary_account_id`, `amount`, `currency`, `amount_usd` (FX as a derived claim), `purpose`, `txn_ref`, `date`.

Edge: payer paid beneficiary.

#### Document

Stored file or captured HTML. `content_hash` (SHA-256; FtM uses SHA-1 — we should not), `mime`, `byte_size`, `storage_key` (object store path), `page_count`, `plain_text`, `fts` (tsvector generated), `embedding vector`, `authored_at`, `published_at`, `retrieved_at`, `parent_id` (folder/email).

#### Source

The publisher / origin, distinct from a file. `kind`: `news | registry | court | gazette | website | leak | user_upload | database`. `name`, `url`, `publisher`, `reliability` (A–F or 1–6, OpenCTI-style, **on the source**), `license`, `retrieved_at`, `content_hash` of the fetch.

Lineage: `duplicate_of → Source`, `derived_from → Source`. Wire reprints set `duplicate_of` to the originating wire.

#### Claim  (first-class; not in FtM)

One propositional assertion.

```
id
investigation_id     NULLABLE
subject_id           -- entity the claim is about
predicate            -- OWNS | DIRECTS | PAID | LOCATED_AT | ALIAS_OF | …
object_id            NULLABLE   -- other entity
object_literal       jsonb NULL -- amount, date, name when not an entity
epistemic            NOT NULL
polarity             ASSERTED | DENIED
text                 -- natural language rendering
valid_from, valid_to, observed_at
method               MANUAL | RULE | MODEL_OBSERVATION | IMPORT
model_id             NULLABLE   -- if MODEL_OBSERVATION
superseded_by        uuid NULL
```

A Claim **must** have ≥1 Evidence row. A MODEL_OBSERVATION claim cannot change entity projections until a human or rule promotes `epistemic` out of INFERENCE / MODEL_OBSERVATION.

#### Evidence

A located span inside a Document/Source supporting a Claim.

```
id
claim_id
document_id
source_id
locator          -- page, xPath, JSON pointer, paragraph index, char offset
quote            -- exact text, immutable
char_start, char_end
extractor
extracted_at
```

No claim without a quote or an equivalent locator (registry field path).

#### Relationship

Materialised, queryable edge. Built from Claims with entity objects.

```
id
canonical_id
kind             OWNS | DIRECTS | MEMBER_OF | REPRESENTS | EMPLOYS
                 | FAMILY | SUCCESSOR_OF | PAID | LOCATED_AT | PARTY_TO | OTHER
from_id, to_id
directed         boolean
role, percentage, shares
valid_from, valid_to, observed_at
epistemic
claim_ids uuid[] -- supporting claims
```

Do not encode ownership as `Company.parent`. Always a Relationship.

#### Event

Time-bounded happening: meeting, raid, election, filing, accident. `name`, `location`, `start`, `end`, `participant_ids[]`, `document_ids[]`. Epistemic on the Event and on each participation.

#### Investigation

Workspace. Aleph “investigation collection.”

`id`, `title`, `status`, `created_by`, `acl` (local users later; single-user now). Contains: sources, documents, entity links, claims, hypotheses, saved graphs.

Library **Datasets** are investigations with `kind=dataset` and a connector owner, or a separate `dataset` table if that stays cleaner. v1: `investigation.kind IN ('investigation','dataset')`.

#### Hypothesis

Testable statement owned by an Investigation. Not an entity in the world graph.

`text`, `status` (open | supported | contradicted | abandoned), `claim_ids[]`, `updated_at`. Reports argue hypotheses; they do not create them.

### 10.4 Identifier and Address (supporting)

**Identifier:** `scheme` (lei, inn, passport, vin, iban, …), `value` (normalised), `original`, `jurisdiction`, `holder_id`, `valid_from`, `valid_to`. Strong schemes (`lei`, `iban`, `passport+country`) are auto-block keys.

**Address:** `full` (matchable, fingerprinted), `street`, `city`, `postcode`, `region`, `country`, `lat`, `lon`. Entities link via Relationship `LOCATED_AT` or an `address_id` array — prefer Relationship so it can expire.

### 10.5 Statement table (persistence)

Do not stop at merged entities. One table `statements`:

```
id, entity_id, canonical_id, schema, prop, prop_type,
value, original_value, lang,
dataset, origin, source_id, document_id, claim_id, evidence_id,
epistemic, valid_from, valid_to,
first_seen, last_seen, extracted_at, extractor,
external  -- pending review
```

Entity rows in `entities` are `DISTINCT ON (canonical_id)` projections with a `properties jsonb` cache, rebuilt on statement change.

---

## 11. Claims / evidence / provenance on top of FtM-like entities

FtM `proof` → Document is too coarse. TRACE needs:

| Layer | What it records | FtM analogue |
|---|---|---|
| Source | Publisher + reliability + license + lineage | `dataset` + `publisher` + `sourceUrl` |
| Document | Bytes + hash + text | `Document` |
| Evidence | Span + quote | **none** (closest: `indexText` / `Note`) |
| Claim | Proposition + epistemic + method | **none** (properties are un-qualified facts) |
| Statement | Property value + claim_id | FtM statement |
| Entity projection | Merged view | FtM entity |
| LLM row | MODEL_OBSERVATION claim | **none** — would have been a property write |

**Promotion pipeline**

1. Connector or user adds Source + Document.
2. Extractor writes Evidence quotes (no entities yet).
3. Extractor or human writes Claims citing Evidence (`epistemic=REPORTED` or `MODEL_OBSERVATION`).
4. Resolver may attach `subject_id` / `object_id` as *candidates*.
5. Rule or human sets `epistemic` to OBSERVED / COURT_FINDING / VERIFIED.
6. Projector upserts entity properties and Relationship rows **only from claims above INFERENCE/MODEL_OBSERVATION**, keeping statement provenance.

**Contradiction:** two claims, same `(subject, predicate, object)` overlapping `valid_*`, different polarity or incompatible literals → flag. Do not delete. `CONTRADICTED` / `DISPROVED` are states, not deletes.

**Source lineage:** if Document B’s text is near-duplicate of Document A (hash, simhash, or citation), set `source_b.duplicate_of = source_a`. Corroboration count uses **lineage roots**, not URL count.

---

## 12. Job queue: Dramatiq vs Celery (FastAPI + Redis + Docker)

**Docs**

- Dramatiq install (Redis extra): <https://dramatiq.io/installation.html>
- Dramatiq guide (actors, retries, Redis broker): <https://dramatiq.io/guide.html>
- Celery brokers: <https://docs.celeryq.dev/en/stable/getting-started/backends-and-brokers/>
- Celery `task_acks_late` (default **Disabled** — ack before execute): <https://docs.celeryq.dev/en/stable/userguide/configuration.html>

| | Dramatiq | Celery |
|---|---|---|
| Redis broker | First-party `RedisBroker` | Stable |
| Default ack | After processing (safer) | Before processing unless `task_acks_late=True` |
| API | `@dramatiq.actor` + `.send()` | `@app.task` + `.delay()` |
| Retries | Built-in exponential, per-actor `max_retries` | Built-in, more knobs |
| Scheduling | `send_with_options(delay=)` only; “broker is not a database” | Celery Beat for cron |
| Result backend | Optional | Commonly Redis |
| FastAPI fit | Small worker process, JSON args | Heavier app factory |
| Tests | `StubBroker` | `task_always_eager` |
| Complexity | Low | High (historic uppercase settings, canvas, Beat) |

**Recommendation: Dramatiq + Redis** for v1.

Reasons: SPEC already has Redis; Dramatiq’s Redis broker is documented and first-party; safer ack default for ingest (a killed worker redelivers); one worker service in compose; JSON-encodable job args (entity_id, document_id).

Use **queues by actor**: `ingest`, `extract`, `resolve`, `embed` so a PDF parse cannot starve ER.

Scheduled crawls: a tiny FastAPI/`apscheduler` or Dramatiq delay loops; if we outgrow that, add Celery Beat later — do not start with it.

Do **not** add RabbitMQ in v1 (Aleph/ingest-file did; we do not need it).

---

## 13. Graph visualisation: React Flow vs Cytoscape.js

**React Flow** (`@xyflow/react`): MIT, <https://github.com/xyflow/xyflow/blob/main/LICENSE>, <https://xyflow.com/open-source>. Custom React nodes, pan/zoom, controlled `nodes`/`edges` state. Built for editors.

**Cytoscape.js:** MIT, <https://github.com/cytoscape/cytoscape.js/blob/master/LICENSE>. Graph-theory library + renderer; many layouts; canvas performance on large nets.

| Need | Choice |
|---|---|
| Investigation graph in Next.js: entity cards, expand neighbours, evidence drawer, hypothesis pins | **React Flow** |
| Hairball of 50k nodes, biology-style layouts, graph algorithms in-browser | Cytoscape.js |
| v1 | React Flow. Cap visible subgraph (2-hop / 200 nodes) with “load more”. |

Cytoscape remains allowed later as a “network analysis” view; do not make it the primary UX.

---

## 14. pgvector + Postgres FTS hybrid search (starting point)

**Docs**

- pgvector hybrid section: <https://github.com/pgvector/pgvector#hybrid-search>
- RRF example: <https://github.com/pgvector/pgvector-python/blob/master/examples/hybrid_search/rrf.py>
- Postgres FTS: <https://www.postgresql.org/docs/current/textsearch-intro.html>
- GIN indexes: <https://www.postgresql.org/docs/current/textsearch-tables.html>

No OpenSearch in v1. One database.

```sql
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE documents (
  id            uuid PRIMARY KEY,
  content_hash  text UNIQUE NOT NULL,
  mime          text,
  plain_text    text,
  fts           tsvector GENERATED ALWAYS AS
                  (to_tsvector('simple', coalesce(plain_text, ''))) STORED,
  embedding     vector(768),           -- pick one local model, freeze dim
  published_at  timestamptz,
  investigation_id uuid
);

CREATE INDEX documents_fts_gin ON documents USING GIN (fts);
CREATE INDEX documents_embedding_hnsw ON documents
  USING hnsw (embedding vector_cosine_ops);
```

Use `'simple'` (or a multilingual config) not `'english'` as the only config — investigations are not English-only. Add language-specific columns later.

**Query (RRF, k=60, from pgvector-python example):**

```sql
WITH semantic AS (
  SELECT id, RANK() OVER (ORDER BY embedding <=> :qvec) AS rank
  FROM documents
  ORDER BY embedding <=> :qvec
  LIMIT 20
),
keyword AS (
  SELECT id,
         RANK() OVER (ORDER BY ts_rank_cd(fts, query) DESC) AS rank
  FROM documents, plainto_tsquery('simple', :q) query
  WHERE fts @@ query
  ORDER BY ts_rank_cd(fts, query) DESC
  LIMIT 20
)
SELECT COALESCE(semantic.id, keyword.id) AS id,
       COALESCE(1.0 / (60 + semantic.rank), 0)
     + COALESCE(1.0 / (60 + keyword.rank), 0) AS score
FROM semantic
FULL OUTER JOIN keyword ON semantic.id = keyword.id
ORDER BY score DESC
LIMIT 20;
```

Also FTS-index `statements.value` where `prop_type IN ('name','text','identifier','address')` so entity search does not require ES. Identifier search is `=` / `LIKE` on `identifiers.value`, not FTS.

Embeddings: local model in the worker (ingest queue), never block the API. Until vectors exist, keyword-only is acceptable.

---

## 15. What to implement first (engineer sequence)

1. Postgres: `sources`, `documents`, `evidence`, `claims`, `statements`, `entities`, `relationships`, `identifiers`, `investigations`, `hypotheses`. Generated FTS. pgvector column nullable.
2. Object store: SHA-256 content-addressed files.
3. Dramatiq worker: `ingest_document` (hash, MIME, Tika/pypdfium2, write Document + Evidence paragraphs).
4. Claim writer API (manual) enforcing evidence FK + epistemic enum.
5. Projector: statements → entities/relationships.
6. ER: identifier equality auto-merge; name fingerprint candidates; judgement table; no LLM auto-merge.
7. React Flow investigation graph from `relationships`.
8. Hybrid search on documents.
9. Optional OpenSanctions/yente **adapter** (MIT code, CC BY-NC data, connector isolated).
10. FtM JSON **exporter** if we need to talk to yente — not an importer that becomes the system of record.

---

## 16. Source index (URLs actually used)

| # | Source |
|---|---|
| 1 | <https://raw.githubusercontent.com/opensanctions/followthemoney/main/LICENSE> |
| 2 | <https://github.com/opensanctions/followthemoney> |
| 3 | <https://followthemoney.tech/docs/> |
| 4 | <https://followthemoney.tech/docs/statements/> |
| 5 | <https://followthemoney.tech/docs/namespace/> |
| 6 | <https://followthemoney.tech/docs/cli/> |
| 7 | <https://followthemoney.tech/docs/fragments/> |
| 8 | <https://followthemoney.tech/explorer/types/> |
| 9 | <https://followthemoney.tech/explorer/types/date> |
| 10 | <https://followthemoney.tech/explorer/schemata/Person/> |
| 11 | <https://github.com/opensanctions/followthemoney/tree/main/followthemoney/schema> |
| 12 | YAML: Thing, Interval, Interest, Person, Organization, Company, LegalEntity, Asset, Vehicle, RealEstate, Security, CryptoWallet, Payment, Contract, CourtCase, Identification, Address, Family, Ownership, Directorship, Membership, Representation, Employment, Succession, Document, Event — all under `followthemoney/schema/` on `main` |
| 13 | <https://raw.githubusercontent.com/alephdata/aleph/develop/LICENSE.txt> |
| 14 | <https://docs.aleph.occrp.org/developers/> |
| 15 | <https://docs.aleph.occrp.org/developers/installation/> |
| 16 | <https://docs.aleph.occrp.org/developers/followthemoney> |
| 17 | <https://docs.aleph.occrp.org/developers/reference/glossary> |
| 18 | <https://docs.aleph.occrp.org/users/investigations/overview/> |
| 19 | <https://raw.githubusercontent.com/alephdata/ingest-file/main/LICENSE> |
| 20 | <https://github.com/alephdata/ingest-file> (README license note 3.18.4) |
| 21 | <https://raw.githubusercontent.com/alephdata/followthemoney-store/main/LICENSE> |
| 22 | <https://raw.githubusercontent.com/alephdata/followthemoney-store/main/ftmstore/dataset.py> |
| 23 | <https://raw.githubusercontent.com/opensanctions/opensanctions/main/LICENSE> |
| 24 | <https://raw.githubusercontent.com/opensanctions/nomenklatura/main/LICENSE> |
| 25 | <https://www.opensanctions.org/docs/entities/> |
| 26 | <https://www.opensanctions.org/docs/identifiers/> |
| 27 | <https://www.opensanctions.org/docs/api/matching/> |
| 28 | <https://www.opensanctions.org/docs/api/search/> |
| 29 | <https://www.opensanctions.org/docs/opensource/> |
| 30 | <https://github.com/opensanctions/nomenklatura/blob/main/README.md> |
| 31 | <https://github.com/opensanctions/fingerprints/blob/main/README.md> |
| 32 | <https://raw.githubusercontent.com/smicallef/spiderfoot/master/LICENSE> |
| 33 | <https://github.com/smicallef/spiderfoot> |
| 34 | <https://raw.githubusercontent.com/lanmaster53/recon-ng/master/LICENSE> |
| 35 | <https://github.com/lanmaster53/recon-ng/wiki/Development-Guide> |
| 36 | <https://github.com/apache/tika> (Apache-2.0) |
| 37 | <https://github.com/pymupdf/PyMuPDF> (AGPL-3.0) |
| 38 | <https://raw.githubusercontent.com/OpenCTI-Platform/opencti/master/LICENSE> |
| 39 | <https://docs.opencti.io/latest/usage/reliability-confidence/> |
| 40 | <https://docs.opencti.io/latest/usage/containers/> |
| 41 | <https://docs.opencti.io/latest/usage/exploring-analysis/> |
| 42 | <https://dramatiq.io/installation.html> |
| 43 | <https://dramatiq.io/guide.html> |
| 44 | <https://docs.celeryq.dev/en/stable/getting-started/backends-and-brokers/> |
| 45 | <https://docs.celeryq.dev/en/stable/userguide/configuration.html> (`task_acks_late`) |
| 46 | <https://github.com/xyflow/xyflow/blob/main/LICENSE> |
| 47 | <https://github.com/cytoscape/cytoscape.js/blob/master/LICENSE> |
| 48 | <https://github.com/pgvector/pgvector> hybrid search |
| 49 | <https://www.postgresql.org/docs/current/textsearch-intro.html> |
| 50 | Dharma Kavach `SPEC.md` §§2, 3, 4, 5 |

---

*End of note. Implement the schema in `packages/schemas` / `apps/api` from §10, not from FtM YAML.*
