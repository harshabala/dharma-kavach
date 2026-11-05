from __future__ import annotations

import difflib
import re
import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.claim import Claim
from app.models.entity import Entity, EntityIdentifier
from app.models.relationship import Relationship

HONORIFICS_REGEX = re.compile(r"\b(mr|mrs|ms|shri|smt|dr|prof|m/s)\b[.]?", re.IGNORECASE)
CORP_SUFFIXES_REGEX = re.compile(
    r"\b(pvt|private|ltd|limited|inc|incorporated|llc|corp|corporation)\b[.]?", re.IGNORECASE
)
CLEAN_PUNCT_REGEX = re.compile(r"[^\w\s]")


def normalize_entity_name(name: str) -> str:
    """Normalizes an entity name by stripping honorifics, corporate legal suffixes, and punctuation."""
    if not name:
        return ""
    text = name.strip()
    # Remove honorifics
    text = HONORIFICS_REGEX.sub("", text)
    # Remove corporate suffixes
    text = CORP_SUFFIXES_REGEX.sub("", text)
    # Remove punctuation
    text = CLEAN_PUNCT_REGEX.sub(" ", text)
    # Normalize whitespaces and lowercase
    return " ".join(text.lower().split())


def find_resolution_candidates(
    db: Session, investigation_id: uuid.UUID | None = None
) -> list[dict[str, Any]]:
    """Identifies potential duplicate entities using deterministic and fuzzy matching."""
    query = select(Entity)
    if investigation_id:
        query = query.where(Entity.investigation_id == investigation_id)
    entities = list(db.scalars(query).all())

    candidates: list[dict[str, Any]] = []
    seen_pairs: set[tuple[uuid.UUID, uuid.UUID]] = set()

    for i in range(len(entities)):
        e_a = entities[i]
        norm_a = normalize_entity_name(e_a.canonical_name)
        idents_a = {
            (ident.scheme.lower(), ident.value.strip().lower()) for ident in e_a.identifiers
        }

        for j in range(i + 1, len(entities)):
            e_b = entities[j]
            pair_key = (min(e_a.id, e_b.id), max(e_a.id, e_b.id))
            if pair_key in seen_pairs:
                continue

            # Stage 1: Exact identifier match
            idents_b = {
                (ident.scheme.lower(), ident.value.strip().lower()) for ident in e_b.identifiers
            }
            common_idents = idents_a & idents_b
            if common_idents:
                seen_pairs.add(pair_key)
                matched_scheme, matched_val = next(iter(common_idents))
                candidates.append(
                    {
                        "entity_a_id": e_a.id,
                        "entity_b_id": e_b.id,
                        "entity_a_name": e_a.canonical_name,
                        "entity_b_name": e_b.canonical_name,
                        "score": 1.0,
                        "method": "EXACT_IDENTIFIER",
                        "reason": f"Shared {matched_scheme.upper()}: {matched_val}",
                    }
                )
                continue

            # Entities of different schema (e.g. Person vs Company) shouldn't merge on name alone
            if e_a.schema != e_b.schema:
                continue

            norm_b = normalize_entity_name(e_b.canonical_name)

            # Stage 2: Normalized name match
            if norm_a and norm_b and norm_a == norm_b:
                seen_pairs.add(pair_key)
                candidates.append(
                    {
                        "entity_a_id": e_a.id,
                        "entity_b_id": e_b.id,
                        "entity_a_name": e_a.canonical_name,
                        "entity_b_name": e_b.canonical_name,
                        "score": 0.95,
                        "method": "EXACT_NAME_NORMALIZED",
                        "reason": f"Identical normalized name: '{norm_a}'",
                    }
                )
                continue

            # Stage 5: Fuzzy similarity scoring
            if norm_a and norm_b:
                sim = difflib.SequenceMatcher(None, norm_a, norm_b).ratio()
                if sim >= 0.85:
                    seen_pairs.add(pair_key)
                    candidates.append(
                        {
                            "entity_a_id": e_a.id,
                            "entity_b_id": e_b.id,
                            "entity_a_name": e_a.canonical_name,
                            "entity_b_name": e_b.canonical_name,
                            "score": round(sim, 2),
                            "method": "NAME_SIMILARITY",
                            "reason": f"Fuzzy name similarity ({round(sim * 100)}%)",
                        }
                    )

    candidates.sort(key=lambda x: x["score"], reverse=True)
    return candidates


def merge_entities(
    db: Session,
    investigation_id: uuid.UUID,
    source_entity_id: uuid.UUID,
    target_entity_id: uuid.UUID,
) -> Entity:
    """Merges source_entity into target_entity, updating all claims, relationships, and aliases."""
    if source_entity_id == target_entity_id:
        raise ValueError("Cannot merge an entity into itself")

    source = db.get(Entity, source_entity_id)
    target = db.get(Entity, target_entity_id)

    if not source or not target:
        raise ValueError("Source or target entity not found")
    if source.investigation_id != investigation_id or target.investigation_id != investigation_id:
        raise ValueError("Entities must belong to the specified investigation")

    # Merge aliases
    current_aliases = set(target.aliases or [])
    if (
        source.canonical_name not in current_aliases
        and source.canonical_name != target.canonical_name
    ):
        current_aliases.add(source.canonical_name)
    for alias in source.aliases or []:
        if alias != target.canonical_name:
            current_aliases.add(alias)
    target.aliases = sorted(list(current_aliases))

    # Merge identifiers
    target_ident_keys = {
        (ident.scheme.lower(), ident.value.strip().lower(), (ident.jurisdiction or "").lower())
        for ident in target.identifiers
    }
    for s_ident in list(source.identifiers):
        key = (
            s_ident.scheme.lower(),
            s_ident.value.strip().lower(),
            (s_ident.jurisdiction or "").lower(),
        )
        if key not in target_ident_keys:
            target.identifiers.append(
                EntityIdentifier(
                    scheme=s_ident.scheme,
                    value=s_ident.value,
                    jurisdiction=s_ident.jurisdiction,
                )
            )

    # Merge properties
    merged_props = dict(target.properties or {})
    source_props = dict(source.properties or {})
    merged_history = merged_props.get("_merge_history", [])
    merged_history.append(
        {
            "merged_entity_id": str(source.id),
            "merged_canonical_name": source.canonical_name,
            "merged_properties": {k: v for k, v in source_props.items() if not k.startswith("_")},
        }
    )
    for k, v in source_props.items():
        if k not in merged_props and not k.startswith("_"):
            merged_props[k] = v
    merged_props["_merge_history"] = merged_history
    target.properties = merged_props

    # Re-point claims where source is subject or object
    claims_sub = db.scalars(select(Claim).where(Claim.subject_entity_id == source_entity_id)).all()
    for claim in claims_sub:
        claim.subject_entity_id = target_entity_id

    claims_obj = db.scalars(select(Claim).where(Claim.object_entity_id == source_entity_id)).all()
    for claim in claims_obj:
        claim.object_entity_id = target_entity_id

    # Re-point relationships
    sub_rels = db.scalars(
        select(Relationship).where(Relationship.subject_id == source_entity_id)
    ).all()
    for rel in sub_rels:
        rel.subject_id = target_entity_id

    obj_rels = db.scalars(
        select(Relationship).where(Relationship.object_id == source_entity_id)
    ).all()
    for rel in obj_rels:
        rel.object_id = target_entity_id

    db.flush()

    # Deduplicate relationships after merge
    seen_rels: dict[tuple[uuid.UUID, str, uuid.UUID], Relationship] = {}
    all_affected_rels = db.scalars(
        select(Relationship).where(
            Relationship.investigation_id == investigation_id,
            (Relationship.subject_id == target_entity_id)
            | (Relationship.object_id == target_entity_id),
        )
    ).all()

    for r in all_affected_rels:
        key = (r.subject_id, r.predicate, r.object_id)
        if key in seen_rels:
            # Merge evidence_ids into the existing relationship and delete duplicate
            existing = seen_rels[key]
            merged_ev = list(set((existing.evidence_ids or []) + (r.evidence_ids or [])))
            existing.evidence_ids = merged_ev
            db.delete(r)
        else:
            seen_rels[key] = r

    # Delete source entity
    db.delete(source)
    db.flush()
    return target
