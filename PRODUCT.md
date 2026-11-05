# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Investigative journalists, forensic accountants, anti-corruption watchdogs, and civil society researchers conducting deep investigations into complex multi-jurisdictional financial fraud, asset ownership, and political influence networks.

## Product Purpose

Dharma Kavach provides an evidence-first, local-first investigative intelligence platform. It transforms unstructured documents (registries, corporate filings, press reports, whistleblower leaks) into an immutable, audited knowledge graph of entities, temporal relationships, financial flows, and cross-source contradictions—without ever manufacturing certainty or relying on ungrounded generative summaries.

## Positioning

Unlike conventional intelligence tools that offer opaque AI summaries or loose entity linking, Dharma Kavach enforces strict evidentiary provenance: no claim, relationship, or financial valuation can exist without pointing to a verified character span in an ingested document. It treats conflicting claims from independent sources as first-class contradictions rather than averaging them away.

## Operating Context

- High-stakes, adversarial investigative reporting environments where every factual assertion must withstand legal defamation scrutiny and forensic audit.
- Air-gapped, privacy-sensitive local deployments avoiding cloud leaks or third-party intelligence disclosure.
- Handling messy Indian and global filings (MCA corporate registry, RoC filings, land deeds, affidavits, PAN/CIN records).

## Capabilities and Constraints

- **Evidence Ingestion:** Ingests PDFs, text, and URLs with SSRF protection (DNS pinning, loopback/private/CGNAT blocking) and multi-version document history.
- **Rule-based & Deterministic Extraction:** Extracts people, companies, properties, shareholdings, directorships, valuations, and dates with character-level quote spans.
- **Entity Resolution:** Multi-stage deterministic (PAN/CIN exact matching) and normalized fuzzy matching with human-in-the-loop review and audit-logged non-destructive merges.
- **Temporal Knowledge Graph:** 1-to-3 hop recursive graph exploration, shortest path discovery, and time-sliced relationship filtering.
- **Contradiction Detection:** Automatic flagging of value and temporal discrepancies across independent documents, distinguishing semantic valuation types (market vs registered value) from direct contradictions.
- **Financial Forensics:** Net Worth calculation, expected wealth scenario modeling, and flagging of `UNRECONCILED_RESIDUAL` wealth.
- **Strict Evidence Reporting:** Markdown and HTML report generation enforcing 100% citation coverage, mathematically rejecting ungrounded allegations.

## Brand Commitments

- **Name:** Dharma Kavach (Shield of Righteous Truth).
- **Tone & Voice:** Forensic, sober, rigorous, unembellished, evidence-driven. Never dramatic or sensationalist.
- **Visual Personality:** High-density, precise, dark-mode/slate forensic intelligence aesthetic. Clean tabular data, clear provenance badges, legible typography.

## Evidence on Hand

- Standard Golden Test Fixture: The Arun Kumar / AK Holdings / Property X investigation scenario (`tests/fixtures_golden.py`), including corporate filings, registry records, and multi-source conflicting valuations.

## Product Principles

1. **Evidence Before Narrative:** Every statement must trace to an immutable evidence row; ungrounded claims do not exist in the graph.
2. **Preserve Provenance & Contradictions:** Divergent claims from independent sources are flagged for investigation, never averaged or smoothed.
3. **Relationships are Temporal:** People join and leave boards, properties are bought and sold; connections carry explicit validity windows.
4. **No Manufactured Certainty:** Residual unexplained wealth is categorized as `UNRECONCILED_RESIDUAL`, not defamatory labels.
5. **Human-in-the-Loop Adjudication:** High-risk entity merges and contradictory findings empower the investigative journalist rather than making automated assumptions.

## Accessibility & Inclusion

WCAG 2.1 AA contrast compliance, keyboard-navigable graph and timeline inspectors, clear semantic landmarks, and full screen-reader accessibility for tabular evidentiary records.
