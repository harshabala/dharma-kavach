from __future__ import annotations

import collections
import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.claim import Claim
from app.models.entity import Entity
from app.models.evidence import Evidence


def detect_contradictions(
    db: Session,
    investigation_id: uuid.UUID,
) -> list[dict[str, Any]]:
    """Analyzes claims within an investigation to detect factual conflicts and semantic differences."""
    claims_query = select(Claim).where(Claim.investigation_id == investigation_id)
    claims = list(db.scalars(claims_query).all())

    # Pre-fetch entities and evidence
    entity_ids = {c.subject_entity_id for c in claims if c.subject_entity_id}
    entities_map: dict[uuid.UUID, Entity] = {}
    if entity_ids:
        for ent in db.scalars(select(Entity).where(Entity.id.in_(entity_ids))).all():
            entities_map[ent.id] = ent

    evidence_ids = {c.evidence_id for c in claims if c.evidence_id}
    evidence_map: dict[uuid.UUID, Evidence] = {}
    if evidence_ids:
        for ev in db.scalars(select(Evidence).where(Evidence.id.in_(evidence_ids))).all():
            evidence_map[ev.id] = ev

    # Group claims by (subject_entity_id, predicate, object_entity_id)
    grouped: dict[tuple[uuid.UUID | None, str, uuid.UUID | None], list[Claim]] = (
        collections.defaultdict(list)
    )
    for c in claims:
        grouped[(c.subject_entity_id, c.predicate.lower().strip(), c.object_entity_id)].append(c)

    results: list[dict[str, Any]] = []

    for (subject_id, predicate, object_id), group in grouped.items():
        if len(group) < 2:
            continue

        subject_name = (
            entities_map[subject_id].canonical_name
            if subject_id and subject_id in entities_map
            else "Unknown"
        )

        for i in range(len(group)):
            c_a = group[i]
            for j in range(i + 1, len(group)):
                c_b = group[j]

                # Check value differences
                val_a = (c_a.value or "").strip()
                val_b = (c_b.value or "").strip()

                val_type_a = c_a.extra.get("valuation_type") or c_a.extra.get("claim_subtype")
                val_type_b = c_b.extra.get("valuation_type") or c_b.extra.get("claim_subtype")

                # Both have values and they differ
                if val_a and val_b and val_a != val_b:
                    is_semantic_diff = val_type_a and val_type_b and val_type_a != val_type_b
                    c_type = "SEMANTIC_DIFFERENCE" if is_semantic_diff else "DIRECT_CONTRADICTION"
                    severity = "INFO" if is_semantic_diff else "HIGH"

                    ev_a = evidence_map.get(c_a.evidence_id) if c_a.evidence_id else None
                    ev_b = evidence_map.get(c_b.evidence_id) if c_b.evidence_id else None

                    is_independent = bool(
                        c_a.source_id is not None
                        and c_b.source_id is not None
                        and c_a.source_id != c_b.source_id
                    )

                    results.append(
                        {
                            "type": c_type,
                            "severity": severity,
                            "subject_id": str(subject_id) if subject_id else None,
                            "subject_name": subject_name,
                            "predicate": predicate,
                            "explanation": (
                                f"Semantic distinction between '{val_type_a}' ({val_a}) and '{val_type_b}' ({val_b})"
                                if is_semantic_diff
                                else f"Conflicting values: '{val_a}' vs '{val_b}' from sources"
                            ),
                            "is_independent_sources": is_independent,
                            "claim_a": {
                                "id": str(c_a.id),
                                "value": val_a,
                                "unit": c_a.unit,
                                "date": c_a.date,
                                "evidence_quote": ev_a.quoted_span if ev_a else None,
                                "source_id": str(c_a.source_id) if c_a.source_id else None,
                            },
                            "claim_b": {
                                "id": str(c_b.id),
                                "value": val_b,
                                "unit": c_b.unit,
                                "date": c_b.date,
                                "evidence_quote": ev_b.quoted_span if ev_b else None,
                                "source_id": str(c_b.source_id) if c_b.source_id else None,
                            },
                        }
                    )
                # Check date differences when values match or values empty
                elif c_a.date and c_b.date and c_a.date != c_b.date:
                    is_independent = bool(
                        c_a.source_id is not None
                        and c_b.source_id is not None
                        and c_a.source_id != c_b.source_id
                    )
                    results.append(
                        {
                            "type": "TEMPORAL_CONTRADICTION",
                            "severity": "MEDIUM",
                            "subject_id": str(subject_id) if subject_id else None,
                            "subject_name": subject_name,
                            "predicate": predicate,
                            "explanation": f"Conflicting dates recorded for {predicate}: '{c_a.date}' vs '{c_b.date}'",
                            "is_independent_sources": is_independent,
                            "claim_a": {
                                "id": str(c_a.id),
                                "value": val_a,
                                "date": c_a.date,
                            },
                            "claim_b": {
                                "id": str(c_b.id),
                                "value": val_b,
                                "date": c_b.date,
                            },
                        }
                    )

    return results
