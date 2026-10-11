# ADR-002 FollowTheMoney-inspired model

## Status
Accepted

## Decision
Use FollowTheMoney as conceptual vocabulary (Person, Organization, Company, Asset, Ownership, Directorship, Payment, RealEstate). Own our schema. Add first-class Claim, Evidence, Source lineage, Investigation, Hypothesis.

## Why
FtM is the investigative graph lingua franca. It does not model claim status, evidence spans, or report-grade provenance the way this product requires. Aleph is MIT but a platform fork would swallow the project.

## Consequences
Entities are stored as schema + properties, not 15 rigid tables. Relationships are temporal. We may later emit FtM JSON as an export, not as the internal source of truth.
