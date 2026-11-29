from __future__ import annotations

import difflib
import re
import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.claim import Claim
from app.models.entity import Entity, EntityIdentifier
from app.models.entity_match import EntityMatch
from app.models.event import Event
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
    method: str = "MANUAL",
    reason: str | None = None,
    reviewer: str = "investigator",
    score: float | None = None,
) -> Entity:
    """Merges source into target, records why, and keeps a snapshot so the merge can be undone."""
    if source_entity_id == target_entity_id:
        raise ValueError("Cannot merge an entity into itself")

    source = db.get(Entity, source_entity_id)
    target = db.get(Entity, target_entity_id)

    if not source or not target:
        raise ValueError("Source or target entity not found")
    if source.investigation_id != investigation_id or target.investigation_id != investigation_id:
        raise ValueError("Entities must belong to the specified investigation")

    stated_reason = reason or (
        f"Merged {source.canonical_name} into {target.canonical_name} by investigator review"
    )
    snapshot = _merge_snapshot(db, investigation_id, source, target)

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

    target_ident_keys = {_identifier_key(ident) for ident in target.identifiers}
    for s_ident in list(source.identifiers):
        if _identifier_key(s_ident) not in target_ident_keys:
            target.identifiers.append(
                EntityIdentifier(
                    scheme=s_ident.scheme,
                    value=s_ident.value,
                    jurisdiction=s_ident.jurisdiction,
                )
            )

    merged_props = dict(target.properties or {})
    source_props = dict(source.properties or {})
    merged_history = list(merged_props.get("_merge_history", []))
    merged_history.append(
        {
            "merged_entity_id": str(source.id),
            "merged_canonical_name": source.canonical_name,
            "merged_properties": {k: v for k, v in source_props.items() if not k.startswith("_")},
            "method": method,
            "reason": stated_reason,
        }
    )
    for key, value in source_props.items():
        if key not in merged_props and not key.startswith("_"):
            merged_props[key] = value
    merged_props["_merge_history"] = merged_history
    target.properties = merged_props

    claim_links: list[dict[str, str]] = []
    for claim in db.scalars(select(Claim).where(Claim.subject_entity_id == source_entity_id)).all():
        claim_links.append({"id": str(claim.id), "field": "subject_entity_id"})
        claim.subject_entity_id = target_entity_id
    for claim in db.scalars(select(Claim).where(Claim.object_entity_id == source_entity_id)).all():
        claim_links.append({"id": str(claim.id), "field": "object_entity_id"})
        claim.object_entity_id = target_entity_id
    snapshot["claim_links"] = claim_links

    moved_relationships: list[tuple[uuid.UUID, str]] = []
    original_relationships = {
        str(rel.id): _relationship_snapshot(rel)
        for rel in db.scalars(
            select(Relationship).where(
                (Relationship.subject_id == source_entity_id)
                | (Relationship.object_id == source_entity_id)
            )
        ).all()
    }
    for rel in db.scalars(
        select(Relationship).where(Relationship.subject_id == source_entity_id)
    ).all():
        moved_relationships.append((rel.id, "subject_id"))
        rel.subject_id = target_entity_id
    for rel in db.scalars(
        select(Relationship).where(Relationship.object_id == source_entity_id)
    ).all():
        moved_relationships.append((rel.id, "object_id"))
        rel.object_id = target_entity_id

    source_token = str(source.id)
    target_token = str(target.id)
    event_rewrites: list[dict[str, Any]] = []
    for event in db.scalars(select(Event).where(Event.investigation_id == investigation_id)).all():
        previous = [str(item) for item in (event.entity_ids or [])]
        if source_token not in previous:
            continue
        event_rewrites.append({"id": str(event.id), "entity_ids": previous})
        event.entity_ids = [target_token if item == source_token else item for item in previous]
    snapshot["event_rewrites"] = event_rewrites

    db.flush()

    deleted_ids: set[str] = set()
    mutations: list[dict[str, Any]] = []
    seen_rels: dict[tuple[uuid.UUID, str, uuid.UUID], Relationship] = {}
    all_affected_rels = db.scalars(
        select(Relationship).where(
            Relationship.investigation_id == investigation_id,
            (Relationship.subject_id == target_entity_id)
            | (Relationship.object_id == target_entity_id),
        )
    ).all()
    for rel in all_affected_rels:
        key = (rel.subject_id, rel.predicate, rel.object_id)
        if key in seen_rels:
            existing = seen_rels[key]
            mutations.append(
                {
                    "id": str(existing.id),
                    "evidence_ids": list(existing.evidence_ids or []),
                    "source_ids": list(existing.source_ids or []),
                }
            )
            existing.evidence_ids = list(
                set((existing.evidence_ids or []) + (rel.evidence_ids or []))
            )
            deleted_ids.add(str(rel.id))
            snapshot["deleted_relationships"].append(
                original_relationships.get(str(rel.id), _relationship_snapshot(rel))
            )
            db.delete(rel)
        else:
            seen_rels[key] = rel
    snapshot["relationship_mutations"] = mutations
    snapshot["relationship_links"] = [
        {"id": str(rel_id), "field": field}
        for rel_id, field in moved_relationships
        if str(rel_id) not in deleted_ids
    ]

    db.add(
        EntityMatch(
            investigation_id=investigation_id,
            entity_a_id=source.id,
            entity_b_id=target.id,
            entity_a_name=source.canonical_name,
            entity_b_name=target.canonical_name,
            score=score,
            method=method,
            reason=stated_reason,
            features={
                "source_name": source.canonical_name,
                "target_name": target.canonical_name,
                "source_schema": source.schema,
                "target_schema": target.schema,
            },
            decision="merged",
            reviewer=reviewer,
            evidence={"reason": stated_reason},
            snapshot=snapshot,
        )
    )
    db.delete(source)
    db.flush()
    return target


def apply_exact_identifier_merges(db: Session, investigation_id: uuid.UUID) -> list[dict[str, Any]]:
    """Collapse entities that share an identifier. Name similarity is left for review."""
    applied: list[dict[str, Any]] = []
    while True:
        exact = [
            candidate
            for candidate in find_resolution_candidates(db, investigation_id)
            if candidate["method"] == "EXACT_IDENTIFIER"
        ]
        if not exact:
            return applied
        candidate = exact[0]
        source_id = candidate["entity_b_id"]
        merge_entities(
            db,
            investigation_id,
            source_entity_id=source_id,
            target_entity_id=candidate["entity_a_id"],
            method=candidate["method"],
            reason=candidate["reason"],
            reviewer="system",
            score=candidate["score"],
        )
        match = db.scalar(
            select(EntityMatch).where(
                EntityMatch.investigation_id == investigation_id,
                EntityMatch.entity_a_id == source_id,
                EntityMatch.decision == "merged",
            )
        )
        if match is None:
            raise ValueError("Identifier merge was not recorded")
        applied.append(_decision_dict(match))


def list_merge_decisions(db: Session, investigation_id: uuid.UUID) -> list[dict[str, Any]]:
    rows = db.scalars(
        select(EntityMatch)
        .where(EntityMatch.investigation_id == investigation_id)
        .order_by(EntityMatch.created_at.desc(), EntityMatch.id.desc())
    ).all()
    return [_decision_dict(row) for row in rows]


def unmerge_entities(
    db: Session,
    investigation_id: uuid.UUID,
    match_id: uuid.UUID,
) -> Entity:
    """Restore the source entity and the links a merge moved."""
    match = db.get(EntityMatch, match_id)
    if not match or match.investigation_id != investigation_id:
        raise ValueError("Merge decision not found")
    if match.decision != "merged" or match.reversed_at is not None:
        raise ValueError("Merge has already been reversed")

    target = db.get(Entity, match.entity_b_id)
    if target is None:
        raise ValueError("Surviving entity is no longer in this investigation")
    if db.get(Entity, match.entity_a_id) is not None:
        raise ValueError("Source entity is already present")

    snapshot = match.snapshot or {}
    source_row = snapshot.get("source") or {}
    restored = Entity(
        id=uuid.UUID(source_row["id"]),
        investigation_id=investigation_id,
        schema=source_row["schema"],
        canonical_name=source_row["canonical_name"],
        aliases=list(source_row.get("aliases") or []),
        properties=dict(source_row.get("properties") or {}),
    )
    db.add(restored)
    db.flush()
    for ident in source_row.get("identifiers") or []:
        db.add(
            EntityIdentifier(
                entity_id=restored.id,
                scheme=ident["scheme"],
                value=ident["value"],
                jurisdiction=ident.get("jurisdiction"),
            )
        )

    before = snapshot.get("target_before") or {}
    target.aliases = list(before.get("aliases") or [])
    target.properties = dict(before.get("properties") or {})
    before_keys = {
        (
            str(ident["scheme"]).lower(),
            str(ident["value"]).strip().lower(),
            str(ident.get("jurisdiction") or "").lower(),
        )
        for ident in before.get("identifiers") or []
    }
    for ident in list(target.identifiers):
        if _identifier_key(ident) not in before_keys:
            db.delete(ident)

    for mutation in snapshot.get("relationship_mutations") or []:
        rel = db.get(Relationship, uuid.UUID(mutation["id"]))
        if rel is None:
            continue
        rel.evidence_ids = list(mutation.get("evidence_ids") or [])
        rel.source_ids = list(mutation.get("source_ids") or [])

    for link in snapshot.get("relationship_links") or []:
        rel = db.get(Relationship, uuid.UUID(link["id"]))
        if rel is None:
            continue
        setattr(rel, link["field"], restored.id)

    for row in snapshot.get("deleted_relationships") or []:
        if db.get(Relationship, uuid.UUID(row["id"])) is not None:
            continue
        db.add(_relationship_from_snapshot(row))

    for link in snapshot.get("claim_links") or []:
        claim = db.get(Claim, uuid.UUID(link["id"]))
        if claim is None:
            continue
        setattr(claim, link["field"], restored.id)

    for rewrite in snapshot.get("event_rewrites") or []:
        event = db.get(Event, uuid.UUID(rewrite["id"]))
        if event is None:
            continue
        event.entity_ids = list(rewrite.get("entity_ids") or [])

    match.decision = "reversed"
    match.reversed_at = datetime.now(timezone.utc)
    db.flush()
    db.refresh(restored)
    return restored


def _identifier_key(ident: EntityIdentifier) -> tuple[str, str, str]:
    return (
        ident.scheme.lower(),
        ident.value.strip().lower(),
        (ident.jurisdiction or "").lower(),
    )


def _merge_snapshot(
    db: Session,
    investigation_id: uuid.UUID,
    source: Entity,
    target: Entity,
) -> dict[str, Any]:
    return {
        "source": {
            "id": str(source.id),
            "investigation_id": str(investigation_id),
            "schema": source.schema,
            "canonical_name": source.canonical_name,
            "aliases": list(source.aliases or []),
            "properties": {
                key: value
                for key, value in dict(source.properties or {}).items()
                if not str(key).startswith("_")
            },
            "identifiers": [
                {
                    "scheme": ident.scheme,
                    "value": ident.value,
                    "jurisdiction": ident.jurisdiction,
                }
                for ident in source.identifiers
            ],
        },
        "target_before": {
            "aliases": list(target.aliases or []),
            "properties": dict(target.properties or {}),
            "identifiers": [
                {
                    "scheme": ident.scheme,
                    "value": ident.value,
                    "jurisdiction": ident.jurisdiction,
                }
                for ident in target.identifiers
            ],
        },
        "claim_links": [],
        "relationship_links": [],
        "relationship_mutations": [],
        "deleted_relationships": [],
        "event_rewrites": [],
    }


def _relationship_snapshot(rel: Relationship) -> dict[str, Any]:
    return {
        "id": str(rel.id),
        "investigation_id": str(rel.investigation_id) if rel.investigation_id else None,
        "subject_id": str(rel.subject_id),
        "predicate": rel.predicate,
        "object_id": str(rel.object_id),
        "valid_from": rel.valid_from.isoformat() if rel.valid_from else None,
        "valid_to": rel.valid_to.isoformat() if rel.valid_to else None,
        "observed_at": rel.observed_at.isoformat() if rel.observed_at else None,
        "status": rel.status,
        "confidence": rel.confidence,
        "source_ids": list(rel.source_ids or []),
        "evidence_ids": list(rel.evidence_ids or []),
    }


def _relationship_from_snapshot(row: dict[str, Any]) -> Relationship:
    return Relationship(
        id=uuid.UUID(row["id"]),
        investigation_id=uuid.UUID(row["investigation_id"])
        if row.get("investigation_id")
        else None,
        subject_id=uuid.UUID(row["subject_id"]),
        predicate=row["predicate"],
        object_id=uuid.UUID(row["object_id"]),
        valid_from=_parse_datetime(row.get("valid_from")),
        valid_to=_parse_datetime(row.get("valid_to")),
        observed_at=_parse_datetime(row.get("observed_at")),
        status=row.get("status") or "REPORTED",
        confidence=row.get("confidence"),
        source_ids=list(row.get("source_ids") or []),
        evidence_ids=list(row.get("evidence_ids") or []),
    )


def _parse_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.fromisoformat(value)


def _decision_dict(row: EntityMatch) -> dict[str, Any]:
    return {
        "id": row.id,
        "entity_a_id": row.entity_a_id,
        "entity_b_id": row.entity_b_id,
        "entity_a_name": row.entity_a_name,
        "entity_b_name": row.entity_b_name,
        "score": row.score,
        "method": row.method,
        "reason": row.reason,
        "decision": row.decision,
        "reviewer": row.reviewer,
        "reversed_at": row.reversed_at,
    }
