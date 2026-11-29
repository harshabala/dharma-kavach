from __future__ import annotations

import re
from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.domain.enums import ClaimStatus, EntitySchema
from app.models.claim import Claim
from app.models.document import Document, DocumentChunk
from app.models.entity import Entity
from app.models.event import Event
from app.models.evidence import Evidence
from app.models.investigation import Investigation
from app.models.job import JobRun
from app.models.relationship import Relationship
from app.services.money import crore_to_inr

_SENTENCE = re.compile(r"(?<=[.!?])\s+")
_DATE = re.compile(
    r"(\d{1,2}\s+(?:January|February|March|April|May|June|July|August|"
    r"September|October|November|December)\s+\d{4})",
    re.I,
)
_CRORE = r"₹\s*(\d+(?:\.\d+)?)\s*crore"

_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("directorOf", re.compile(r"(.+?)\s+is a director of\s+(.+?)(?:\s+on\b|[.]|$)", re.I)),
    ("owns", re.compile(r"(.+?)\s+owns\s+(.+?)(?:\s+on\b|[.]|$)", re.I)),
    (
        "registered_value",
        re.compile(rf"registered value of\s+(.+?)\s+is\s+{_CRORE}", re.I),
    ),
    (
        "reported_value",
        re.compile(rf"((?:[A-Z][A-Za-z0-9]*\s+)*[A-Z][A-Za-z0-9]*)\s+is worth\s+{_CRORE}"),
    ),
    ("received", re.compile(rf"(.+?)\s+received\s+{_CRORE}", re.I)),
    (
        "transferred",
        re.compile(rf"(.+?)\s+transferred\s+{_CRORE}\s+to\s+(.+?)(?:\s+on\b|[.]|$)", re.I),
    ),
    (
        "purchased",
        re.compile(rf"(.+?)\s+purchased\s+(.+?)\s+for\s+{_CRORE}", re.I),
    ),
]


def classify_entity(name: str) -> str:
    lowered = name.lower()
    if lowered.startswith("property "):
        return EntitySchema.PROPERTY.value
    if re.search(r"\b(holdings|ltd|limited|pvt|inc|corp|llc)\b", lowered):
        return EntitySchema.COMPANY.value
    return EntitySchema.PERSON.value


def claim_status_for_text(text: str) -> str:
    if re.search(r"\balleged\b", text, re.I):
        return ClaimStatus.ALLEGED.value
    if re.search(r"\breported\b", text, re.I):
        return ClaimStatus.REPORTED.value
    return ClaimStatus.OBSERVED.value


def parse_stated_date(text: str | None) -> datetime | None:
    if not text:
        return None
    for fmt in ("%d %B %Y", "%d %b %Y"):
        try:
            return datetime.strptime(text, fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    return None


def verified_span(document_text: str, quote: str) -> tuple[int, int] | None:
    """Return offsets only when the quote is an exact slice of the document."""
    if not quote:
        return None
    start = document_text.find(quote)
    if start < 0:
        return None
    end = start + len(quote)
    if document_text[start:end] != quote:
        return None
    return start, end


def _clean_name(raw: str) -> str:
    name = re.sub(r"^(the|that|a|an)\s+", "", raw.strip(), flags=re.I)
    name = re.sub(r"\s+", " ", name).strip(" .,;:")
    return name


def extract_investigation(db: Session, investigation: Investigation) -> dict:
    documents = list(
        db.scalars(select(Document).where(Document.investigation_id == investigation.id)).all()
    )
    job = JobRun(
        investigation_id=investigation.id,
        agent="extraction",
        status="RUNNING",
        started_at=datetime.now(timezone.utc),
        input={"document_count": len(documents)},
        output={},
        token_usage={},
        cost={},
    )
    db.add(job)
    db.flush()

    for document in documents:
        chunks = db.scalars(
            select(DocumentChunk)
            .where(DocumentChunk.document_id == document.id)
            .order_by(DocumentChunk.position)
        ).all()
        for chunk in chunks:
            _extract_chunk(db, investigation, document, chunk)

    db.flush()
    summary = {
        "document_count": len(documents),
        "entity_count": _count(db, Entity, investigation.id),
        "claim_count": _count(db, Claim, investigation.id),
        "evidence_count": _count_evidence(db, investigation.id),
        "relationship_count": _count(db, Relationship, investigation.id),
        "event_count": _count(db, Event, investigation.id),
    }
    job.status = "COMPLETED"
    job.finished_at = datetime.now(timezone.utc)
    job.output = summary
    db.commit()
    return summary


def _count(db: Session, model, investigation_id: UUID) -> int:
    return int(
        db.scalar(
            select(func.count())
            .select_from(model)
            .where(model.investigation_id == investigation_id)
        )
        or 0
    )


def _count_evidence(db: Session, investigation_id: UUID) -> int:
    return int(
        db.scalar(
            select(func.count())
            .select_from(Evidence)
            .join(Document, Evidence.document_id == Document.id)
            .where(Document.investigation_id == investigation_id)
        )
        or 0
    )


def _extract_chunk(
    db: Session, investigation: Investigation, document: Document, chunk: DocumentChunk
) -> None:
    text = chunk.text.strip()
    if not text:
        return
    for raw in _SENTENCE.split(text):
        sentence = raw.strip()
        if not sentence:
            continue
        date_match = _DATE.search(sentence)
        date_value = date_match.group(1) if date_match else None
        status = claim_status_for_text(sentence)
        for predicate, pattern in _PATTERNS:
            match = pattern.search(sentence)
            if not match:
                continue
            if verified_span(chunk.text, sentence) is None:
                continue
            _apply_match(
                db,
                investigation,
                document,
                chunk,
                sentence,
                predicate,
                [_clean_name(group) for group in match.groups()],
                date_value,
                status,
            )


def _apply_match(
    db: Session,
    investigation: Investigation,
    document: Document,
    chunk: DocumentChunk,
    sentence: str,
    predicate: str,
    groups: list[str],
    date_value: str | None,
    status: str,
) -> None:
    subject_name, object_name, amount = _names_and_amount(predicate, groups)
    if not subject_name:
        return

    subject = _upsert_entity(db, investigation.id, subject_name)
    obj = _upsert_entity(db, investigation.id, object_name) if object_name else None
    evidence = _upsert_evidence(db, document, chunk, sentence)
    _upsert_claim(
        db,
        investigation.id,
        subject,
        obj,
        predicate,
        amount,
        date_value,
        status,
        document.source_id,
        evidence.id,
        sentence,
    )
    stated_at = parse_stated_date(date_value)
    if obj and predicate in {"directorOf", "owns", "purchased"}:
        _upsert_relationship(
            db,
            investigation.id,
            subject.id,
            predicate,
            obj.id,
            evidence.id,
            status,
            stated_at,
        )
    if amount and predicate in {"received", "transferred", "purchased"}:
        _upsert_event(
            db,
            investigation.id,
            predicate,
            amount,
            sentence,
            evidence.id,
            stated_at,
        )


def _names_and_amount(predicate: str, groups: list[str]) -> tuple[str, str | None, str | None]:
    subject_name = groups[0] if groups else ""
    if predicate in {"registered_value", "reported_value", "received"} and len(groups) >= 2:
        return subject_name, None, crore_to_inr(groups[1])
    if predicate == "transferred" and len(groups) >= 3:
        return subject_name, groups[2], crore_to_inr(groups[1])
    if predicate == "purchased" and len(groups) >= 3:
        return subject_name, groups[1], crore_to_inr(groups[2])
    object_name = groups[1] if len(groups) >= 2 else None
    return subject_name, object_name, None


def _upsert_entity(db: Session, investigation_id: UUID, name: str) -> Entity:
    schema = classify_entity(name)
    existing = db.scalar(
        select(Entity).where(
            Entity.investigation_id == investigation_id,
            Entity.canonical_name == name,
            Entity.schema == schema,
        )
    )
    if existing:
        return existing
    wanted = name.strip().casefold()
    if wanted:
        known = db.scalars(
            select(Entity).where(
                Entity.investigation_id == investigation_id,
                Entity.schema == schema,
            )
        ).all()
        for row in known:
            aliases = row.aliases or []
            if any(str(alias).strip().casefold() == wanted for alias in aliases):
                return row
    row = Entity(
        investigation_id=investigation_id,
        schema=schema,
        canonical_name=name,
        aliases=[],
        properties={},
    )
    db.add(row)
    db.flush()
    return row


def _upsert_evidence(
    db: Session, document: Document, chunk: DocumentChunk, sentence: str
) -> Evidence:
    existing = db.scalar(
        select(Evidence).where(
            Evidence.document_id == document.id,
            Evidence.quoted_span == sentence,
        )
    )
    if existing:
        return existing
    found = verified_span(chunk.text, sentence)
    if found is None:
        raise ValueError("quoted span is not an exact slice of the document")
    start, end = found
    row = Evidence(
        document_id=document.id,
        quoted_span=sentence,
        normalized_text=sentence.lower(),
        page=chunk.page,
        paragraph=chunk.paragraph,
        char_start=start,
        char_end=end,
        extraction_method="rules",
        model=None,
    )
    db.add(row)
    db.flush()
    return row


def _upsert_claim(
    db: Session,
    investigation_id: UUID,
    subject: Entity,
    obj: Entity | None,
    predicate: str,
    amount: str | None,
    date_value: str | None,
    status: str,
    source_id,
    evidence_id: UUID,
    sentence: str,
) -> Claim:
    existing = db.scalar(
        select(Claim).where(
            Claim.investigation_id == investigation_id,
            Claim.predicate == predicate,
            Claim.subject_entity_id == subject.id,
            Claim.evidence_id == evidence_id,
        )
    )
    if existing:
        return existing
    row = Claim(
        investigation_id=investigation_id,
        subject_entity_id=subject.id,
        predicate=predicate,
        object_entity_id=obj.id if obj else None,
        value=amount,
        unit="INR" if amount else None,
        date=date_value,
        claim_status=status,
        source_id=source_id,
        evidence_id=evidence_id,
        extra={"span": sentence, "method": "rules"},
    )
    db.add(row)
    db.flush()
    return row


def _upsert_relationship(
    db: Session,
    investigation_id: UUID,
    subject_id: UUID,
    predicate: str,
    object_id: UUID,
    evidence_id: UUID,
    status: str,
    stated_at: datetime | None,
) -> None:
    existing = db.scalar(
        select(Relationship).where(
            Relationship.investigation_id == investigation_id,
            Relationship.subject_id == subject_id,
            Relationship.predicate == predicate,
            Relationship.object_id == object_id,
        )
    )
    if existing:
        return
    db.add(
        Relationship(
            investigation_id=investigation_id,
            subject_id=subject_id,
            predicate=predicate,
            object_id=object_id,
            observed_at=stated_at or datetime.now(timezone.utc),
            valid_from=stated_at,
            status=status,
            source_ids=[],
            evidence_ids=[str(evidence_id)],
        )
    )
    db.flush()


def _upsert_event(
    db: Session,
    investigation_id: UUID,
    event_type: str,
    amount: str,
    description: str,
    evidence_id: UUID,
    stated_at: datetime | None,
) -> None:
    existing = db.scalar(
        select(Event).where(
            Event.investigation_id == investigation_id,
            Event.event_type == event_type.upper(),
            Event.description == description,
        )
    )
    if existing:
        return
    db.add(
        Event(
            investigation_id=investigation_id,
            event_type=event_type.upper(),
            timestamp=stated_at,
            amount=Decimal(amount),
            currency="INR",
            description=description,
            source_ids=[],
            evidence_ids=[str(evidence_id)],
            actors=[],
            entity_ids=[],
        )
    )
    db.flush()
