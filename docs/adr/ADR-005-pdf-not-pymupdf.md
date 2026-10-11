# ADR-005 PDF extraction without PyMuPDF

## Status
Accepted

## Decision
Do not add PyMuPDF/MuPDF to the core. Phase 3 PDF text extraction will use a permissive library (pypdf or pdfminer.six). Apache Tika may be added later as an optional sidecar.

## Why
PyMuPDF is AGPL-3.0. The spec listed it for convenience; license policy (§4) forbids copying AGPL into core. Research note: `docs/research/ontology-and-architecture.md`.

## Consequences
OCR and exotic PDF features wait. Tika sidecar is the escape hatch for formats Python libraries handle poorly.
