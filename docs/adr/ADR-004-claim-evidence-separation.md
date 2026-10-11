# ADR-004 Claim / evidence separation

## Status
Accepted

## Decision
A claim is never a fact. Evidence is an immutable quoted span from a document version. Claims point at evidence. Findings point at claims. Reports point at findings.

Claim status is an explicit enum (OBSERVED, REPORTED, ALLEGED, …). LLM extracts are MODEL_OBSERVATION until grounded.

## Why
The product fails if narrative becomes source of truth.

## Consequences
Extraction without an evidence span is rejected. Reports fail generation if material claims lack evidence.
