from __future__ import annotations

import re
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.claim import Claim
from app.models.document import Document, DocumentChunk
from app.models.entity import Entity, EntityIdentifier
from app.models.evidence import Evidence
from app.models.relationship import Relationship
from app.schemas.search import (
    ConnectedEntity,
    EvidenceGrounding,
    SearchResponse,
    SearchResultItem,
    SearchResultType,
)


def _tokenize(text: str) -> list[str]:
    return [token.lower() for token in re.findall(r"\w+", text) if len(token) > 1]


def _lexical_score(query: str, target: str) -> float:
    if not target or not query:
        return 0.0
    q_norm = query.strip().lower()
    t_norm = target.strip().lower()
    if q_norm == t_norm:
        return 1.0
    if q_norm in t_norm:
        ratio = len(q_norm) / max(len(t_norm), 1)
        return max(0.7, min(0.95, 0.7 + ratio * 0.25))
    tokens = _tokenize(query)
    if not tokens:
        return 0.0
    matches = sum(1 for tok in tokens if tok in t_norm)
    return (matches / len(tokens)) * 0.65


def search_investigation(
    db: Session,
    investigation_id: UUID,
    query: str,
    *,
    result_type: str | None = None,
    schema_filter: str | None = None,
    status_filter: str | None = None,
    limit: int = 20,
) -> SearchResponse:
    q_clean = query.strip()
    if not q_clean:
        return SearchResponse(query=query, total=0, results=[], facet_counts={})

    tokens = _tokenize(q_clean)
    items: list[SearchResultItem] = []

    allowed_types: set[str] = {"entity", "claim", "document_chunk"}
    if result_type:
        allowed_types = {result_type.lower()}

    # Pre-query all entities in investigation for name lookup
    all_entities = list(
        db.scalars(select(Entity).where(Entity.investigation_id == investigation_id)).all()
    )
    entity_lookup = {e.id: e for e in all_entities}

    # 1. Entity Search
    if "entity" in allowed_types:
        entities = (
            [e for e in all_entities if e.schema == schema_filter]
            if schema_filter
            else all_entities
        )
        identifiers = list(
            db.scalars(
                select(EntityIdentifier)
                .join(Entity, EntityIdentifier.entity_id == Entity.id)
                .where(Entity.investigation_id == investigation_id)
            ).all()
        )
        ident_map: dict[UUID, list[str]] = {}
        for ident in identifiers:
            ident_map.setdefault(ident.entity_id, []).append(ident.value)

        # Pre-query relationships for graph expansion
        all_rels = list(
            db.scalars(
                select(Relationship).where(Relationship.investigation_id == investigation_id)
            ).all()
        )

        for ent in entities:
            name_score = _lexical_score(q_clean, ent.canonical_name)
            alias_scores = [_lexical_score(q_clean, a) for a in (ent.aliases or [])]
            ident_scores = [_lexical_score(q_clean, v) for v in ident_map.get(ent.id, [])]

            best_score = max([name_score] + alias_scores + ident_scores, default=0.0)
            if best_score > 0.3:
                match_reasons = []
                if name_score >= 0.7:
                    match_reasons.append("canonical_name_match")
                if any(s >= 0.7 for s in alias_scores):
                    match_reasons.append("alias_match")
                if any(s >= 0.7 for s in ident_scores):
                    match_reasons.append("identifier_match")
                if not match_reasons:
                    match_reasons.append("token_match")

                # 1-hop graph traversal
                connected: list[ConnectedEntity] = []
                for rel in all_rels:
                    if rel.subject_id == ent.id and rel.object_id in entity_lookup:
                        target = entity_lookup[rel.object_id]
                        connected.append(
                            ConnectedEntity(
                                relationship=rel.predicate,
                                entity_id=target.id,
                                canonical_name=target.canonical_name,
                                entity_schema=target.schema,
                            )
                        )
                    elif rel.object_id == ent.id and rel.subject_id in entity_lookup:
                        source = entity_lookup[rel.subject_id]
                        connected.append(
                            ConnectedEntity(
                                relationship=f"inward_{rel.predicate}",
                                entity_id=source.id,
                                canonical_name=source.canonical_name,
                                entity_schema=source.schema,
                            )
                        )

                snippet_parts = [ent.schema]
                if ent.aliases:
                    snippet_parts.append(f"Aliases: {', '.join(ent.aliases)}")
                if ent.id in ident_map:
                    snippet_parts.append(f"IDs: {', '.join(ident_map[ent.id])}")

                items.append(
                    SearchResultItem(
                        id=ent.id,
                        type=SearchResultType.ENTITY,
                        title=ent.canonical_name,
                        snippet=" · ".join(snippet_parts),
                        score=round(best_score, 4),
                        match_reasons=match_reasons,
                        entity_id=ent.id,
                        entity_schema=ent.schema,
                        connected_entities=connected,
                    )
                )

    # 2. Claim Search
    if "claim" in allowed_types:
        claim_conditions = [Claim.investigation_id == investigation_id]
        if status_filter:
            claim_conditions.append(Claim.claim_status == status_filter)

        claims = list(db.scalars(select(Claim).where(*claim_conditions)).all())
        evidence_ids = {c.evidence_id for c in claims if c.evidence_id}
        evidence_rows = (
            list(db.scalars(select(Evidence).where(Evidence.id.in_(evidence_ids))).all())
            if evidence_ids
            else []
        )
        evidence_map = {ev.id: ev for ev in evidence_rows}
        doc_ids = {ev.document_id for ev in evidence_rows}
        doc_rows = (
            list(db.scalars(select(Document).where(Document.id.in_(doc_ids))).all())
            if doc_ids
            else []
        )
        doc_map = {d.id: d for d in doc_rows}

        for claim in claims:
            subj_name = (
                entity_lookup.get(claim.subject_entity_id).canonical_name
                if claim.subject_entity_id and claim.subject_entity_id in entity_lookup
                else ""
            )
            obj_name = (
                entity_lookup.get(claim.object_entity_id).canonical_name
                if claim.object_entity_id and claim.object_entity_id in entity_lookup
                else ""
            )

            ev_quote = ""
            if claim.evidence_id and claim.evidence_id in evidence_map:
                ev_quote = evidence_map[claim.evidence_id].quoted_span or ""

            c_text_parts = [
                p
                for p in [subj_name, claim.predicate, obj_name, claim.value, claim.date, ev_quote]
                if p
            ]
            c_text = " ".join(c_text_parts)

            score = _lexical_score(q_clean, c_text)
            pred_score = _lexical_score(q_clean, claim.predicate)
            final_score = max(score, pred_score)

            if final_score > 0.3:
                match_reasons = []
                if pred_score >= 0.7:
                    match_reasons.append("predicate_match")
                if ev_quote and _lexical_score(q_clean, ev_quote) >= 0.6:
                    match_reasons.append("evidence_quote_match")
                if not match_reasons:
                    match_reasons.append("claim_text_match")

                evidence_grounding: EvidenceGrounding | None = None
                if claim.evidence_id and claim.evidence_id in evidence_map:
                    ev = evidence_map[claim.evidence_id]
                    doc = doc_map.get(ev.document_id)
                    evidence_grounding = EvidenceGrounding(
                        evidence_id=ev.id,
                        document_id=ev.document_id,
                        document_title=doc.title if doc else None,
                        quoted_span=ev.quoted_span,
                        page=ev.page,
                        paragraph=ev.paragraph,
                    )

                items.append(
                    SearchResultItem(
                        id=claim.id,
                        type=SearchResultType.CLAIM,
                        title=f"{claim.predicate} (Claim)",
                        snippet=ev_quote or c_text,
                        score=round(final_score, 4),
                        match_reasons=match_reasons,
                        claim_id=claim.id,
                        predicate=claim.predicate,
                        claim_status=claim.claim_status,
                        evidence=evidence_grounding,
                    )
                )

    # 3. Document Chunk Search
    if "document_chunk" in allowed_types:
        chunks_query = (
            select(DocumentChunk, Document)
            .join(Document, DocumentChunk.document_id == Document.id)
            .where(Document.investigation_id == investigation_id)
        )
        chunk_results = list(db.execute(chunks_query).all())
        for chunk, doc in chunk_results:
            score = _lexical_score(q_clean, chunk.text)
            if score > 0.3:
                text = chunk.text
                lower_text = text.lower()
                first_pos = -1
                for tok in tokens:
                    pos = lower_text.find(tok)
                    if pos != -1 and (first_pos == -1 or pos < first_pos):
                        first_pos = pos

                if first_pos != -1:
                    start = max(0, first_pos - 40)
                    end = min(len(text), first_pos + 120)
                    snippet = (
                        ("..." if start > 0 else "")
                        + text[start:end]
                        + ("..." if end < len(text) else "")
                    )
                else:
                    snippet = text[:150] + ("..." if len(text) > 150 else "")

                items.append(
                    SearchResultItem(
                        id=chunk.id,
                        type=SearchResultType.DOCUMENT_CHUNK,
                        title=f"{doc.title} (Page {chunk.page or 1})",
                        snippet=snippet,
                        score=round(score, 4),
                        match_reasons=["chunk_text_fts"],
                        document_id=doc.id,
                        chunk_id=chunk.id,
                        evidence=EvidenceGrounding(
                            document_id=doc.id,
                            document_title=doc.title,
                            quoted_span=chunk.text,
                            page=chunk.page,
                            paragraph=chunk.paragraph,
                        ),
                    )
                )

    # Calculate facet counts
    facets: dict[str, int] = {}
    for it in items:
        facets[it.type.value] = facets.get(it.type.value, 0) + 1

    # Sort results by score descending
    items.sort(key=lambda x: x.score, reverse=True)
    results = items[:limit]

    return SearchResponse(
        query=query,
        total=len(items),
        results=results,
        facet_counts=facets,
    )
