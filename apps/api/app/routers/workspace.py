from datetime import datetime
from urllib.parse import urlparse
from uuid import UUID

import httpx
from fastapi import APIRouter, Depends, File, HTTPException, Query, Response, UploadFile
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_investigation
from app.domain.enums import ClaimStatus
from app.domain.rules import amount_has_currency, claim_is_grounded, temporal_range_valid
from app.models.claim import Claim
from app.models.document import Document, DocumentChunk
from app.models.entity import Entity, EntityIdentifier
from app.models.event import Event
from app.models.evidence import Evidence
from app.models.investigation import Hypothesis, Investigation
from app.models.relationship import Relationship
from app.models.source import Source
from app.schemas.domain import (
    ChunkRead,
    ClaimCreate,
    ClaimRead,
    DocumentCreate,
    DocumentRead,
    EntityCreate,
    EntityMergeRequest,
    EntityRead,
    EntityUnmergeRequest,
    EventCreate,
    EventRead,
    EvidenceCreate,
    EvidenceRead,
    ExtractSummary,
    HypothesisCreate,
    HypothesisRead,
    RelationshipCreate,
    RelationshipRead,
    SourceCreate,
    SourceRead,
    UrlIngest,
)
from app.schemas.search import SearchResponse
from app.services.contradiction import detect_contradictions
from app.services.financial import calculate_financial_reconciliation, get_money_flows
from app.services.graph import (
    find_shortest_path,
    get_investigation_graph,
    get_investigation_timeline,
)
from app.services.graph_extract import extract_investigation
from app.services.ingest import ingest_bytes
from app.services.report import generate_investigation_report, validate_report_grounding
from app.services.resolution import (
    apply_exact_identifier_merges,
    find_resolution_candidates,
    list_merge_decisions,
    merge_entities,
    unmerge_entities,
)
from app.services.search import search_investigation
from app.services.ssrf import create_pinned_client, url_is_public_http

MAX_UPLOAD_BYTES = 50 * 1024 * 1024

router = APIRouter(prefix="/api/investigations/{investigation_id}", tags=["workspace"])


def _unprocessable(message: str) -> HTTPException:
    return HTTPException(status_code=422, detail=message)


def _persist(db: Session, row):
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def _list_for(db: Session, model, investigation_id: UUID, order_by=None):
    stmt = select(model).where(model.investigation_id == investigation_id)
    if order_by is not None:
        stmt = stmt.order_by(order_by)
    return list(db.scalars(stmt).all())


def _require_row(db: Session, model, row_id, label: str, investigation_id: UUID | None = None):
    if row_id is None:
        return None
    row = db.get(model, row_id)
    if row is None:
        raise _unprocessable(f"{label} not found")
    if investigation_id is not None:
        owner_id = getattr(row, "investigation_id", None)
        if model is Evidence:
            document = db.get(Document, row.document_id)
            owner_id = document.investigation_id if document else None
        if owner_id != investigation_id:
            raise _unprocessable(f"{label} not found")
    return row


def _get_or_404(db: Session, model, row_id: UUID, label: str):
    row = db.get(model, row_id)
    if row is None:
        raise HTTPException(status_code=404, detail=f"{label} not found")
    return row


def _filename_from_url(url: str) -> str:
    name = urlparse(url).path.rsplit("/", 1)[-1]
    return name or "source.html"


def _read_capped(stream, limit: int) -> bytes:
    buf = bytearray()
    while True:
        chunk = stream.read(64 * 1024)
        if not chunk:
            break
        buf.extend(chunk)
        if len(buf) > limit:
            raise _unprocessable("file exceeds 50MB limit")
    return bytes(buf)


def _fetch_public_url(url: str) -> tuple[bytes, str | None]:
    client = create_pinned_client(timeout=20.0)
    with client:
        with client.stream("GET", url) as response:
            if response.status_code in {301, 302, 303, 307, 308}:
                raise _unprocessable("redirects are not followed")
            response.raise_for_status()
            buf = bytearray()
            for chunk in response.iter_bytes():
                buf.extend(chunk)
                if len(buf) > MAX_UPLOAD_BYTES:
                    raise _unprocessable("file exceeds 50MB limit")
            return bytes(buf), response.headers.get("content-type")


@router.post("/entities", response_model=EntityRead, status_code=201)
def create_entity(
    payload: EntityCreate,
    investigation: Investigation = Depends(require_investigation),
    db: Session = Depends(get_db),
):
    row = Entity(
        investigation_id=investigation.id,
        schema=payload.entity_schema.value,
        canonical_name=payload.canonical_name,
        aliases=payload.aliases,
        properties=payload.properties,
    )
    db.add(row)
    db.flush()
    for ident in payload.identifiers:
        db.add(
            EntityIdentifier(
                entity_id=row.id,
                scheme=ident.get("scheme", "unknown"),
                value=str(ident.get("value", "")),
                jurisdiction=ident.get("jurisdiction"),
            )
        )
    db.commit()
    db.refresh(row)
    return row


@router.get("/entities", response_model=list[EntityRead])
def list_entities(
    investigation: Investigation = Depends(require_investigation),
    db: Session = Depends(get_db),
):
    return _list_for(db, Entity, investigation.id, Entity.canonical_name)


@router.post("/sources", response_model=SourceRead, status_code=201)
def create_source(
    payload: SourceCreate,
    investigation: Investigation = Depends(require_investigation),
    db: Session = Depends(get_db),
):
    domain = payload.domain
    if not domain and payload.url:
        domain = urlparse(payload.url).hostname
    return _persist(
        db,
        Source(
            investigation_id=investigation.id,
            url=payload.url,
            canonical_url=payload.canonical_url or payload.url,
            domain=domain,
            publisher=payload.publisher,
            author=payload.author,
            source_type=payload.source_type.value,
            primary_source=payload.primary_source,
            content_hash=payload.content_hash,
            derived_from_id=payload.derived_from_id,
            duplicate_of_id=payload.duplicate_of_id,
            reliability_dimensions={},
        ),
    )


@router.get("/sources", response_model=list[SourceRead])
def list_sources(
    investigation: Investigation = Depends(require_investigation),
    db: Session = Depends(get_db),
):
    return _list_for(db, Source, investigation.id)


@router.post("/documents", response_model=DocumentRead, status_code=201)
def create_document(
    payload: DocumentCreate,
    investigation: Investigation = Depends(require_investigation),
    db: Session = Depends(get_db),
):
    _require_row(db, Source, payload.source_id, "source", investigation.id)
    return _persist(
        db,
        Document(
            investigation_id=investigation.id,
            source_id=payload.source_id,
            title=payload.title,
            document_type=payload.document_type,
            mime_type=payload.mime_type,
            content_hash=payload.content_hash,
            storage_uri=payload.storage_uri,
            language=payload.language,
            page_count=payload.page_count,
            extraction_status="PENDING",
        ),
    )


@router.get("/documents", response_model=list[DocumentRead])
def list_documents(
    investigation: Investigation = Depends(require_investigation),
    db: Session = Depends(get_db),
):
    return _list_for(db, Document, investigation.id)


@router.post("/evidence", response_model=EvidenceRead, status_code=201)
def create_evidence(
    payload: EvidenceCreate,
    investigation: Investigation = Depends(require_investigation),
    db: Session = Depends(get_db),
):
    document = db.get(Document, payload.document_id)
    if document is None or document.investigation_id != investigation.id:
        raise _unprocessable("document not found")
    return _persist(
        db,
        Evidence(
            document_id=payload.document_id,
            quoted_span=payload.quoted_span,
            normalized_text=payload.quoted_span.lower(),
            page=payload.page,
            paragraph=payload.paragraph,
            char_start=payload.char_start,
            char_end=payload.char_end,
            extraction_method=payload.extraction_method,
            model=payload.model,
        ),
    )


@router.get("/evidence", response_model=list[EvidenceRead])
def list_evidence(
    investigation: Investigation = Depends(require_investigation),
    db: Session = Depends(get_db),
):
    return list(
        db.scalars(
            select(Evidence)
            .join(Document, Evidence.document_id == Document.id)
            .where(Document.investigation_id == investigation.id)
        ).all()
    )


@router.post("/claims", response_model=ClaimRead, status_code=201)
def create_claim(
    payload: ClaimCreate,
    investigation: Investigation = Depends(require_investigation),
    db: Session = Depends(get_db),
):
    status = (
        payload.claim_status.value
        if isinstance(payload.claim_status, ClaimStatus)
        else payload.claim_status
    )
    if not claim_is_grounded(status, payload.evidence_id):
        raise _unprocessable("evidence required for this claim status")
    _require_row(db, Evidence, payload.evidence_id, "evidence", investigation.id)
    _require_row(db, Source, payload.source_id, "source", investigation.id)
    _require_row(db, Entity, payload.subject_entity_id, "subject entity", investigation.id)
    _require_row(db, Entity, payload.object_entity_id, "object entity", investigation.id)
    return _persist(
        db,
        Claim(
            investigation_id=investigation.id,
            subject_entity_id=payload.subject_entity_id,
            predicate=payload.predicate,
            object_entity_id=payload.object_entity_id,
            value=payload.value,
            unit=payload.unit,
            date=payload.date,
            claim_status=status,
            source_id=payload.source_id,
            evidence_id=payload.evidence_id,
            confidence=payload.confidence,
            extra={},
        ),
    )


@router.get("/claims", response_model=list[ClaimRead])
def list_claims(
    investigation: Investigation = Depends(require_investigation),
    db: Session = Depends(get_db),
):
    return _list_for(db, Claim, investigation.id)


@router.post("/relationships", response_model=RelationshipRead, status_code=201)
def create_relationship(
    payload: RelationshipCreate,
    investigation: Investigation = Depends(require_investigation),
    db: Session = Depends(get_db),
):
    _require_row(db, Entity, payload.subject_id, "subject entity", investigation.id)
    _require_row(db, Entity, payload.object_id, "object entity", investigation.id)
    if not temporal_range_valid(payload.valid_from, payload.valid_to):
        raise _unprocessable("valid_from must be on or before valid_to")
    return _persist(
        db,
        Relationship(
            investigation_id=investigation.id,
            subject_id=payload.subject_id,
            predicate=payload.predicate,
            object_id=payload.object_id,
            valid_from=payload.valid_from,
            valid_to=payload.valid_to,
            observed_at=payload.observed_at,
            status=payload.status,
            confidence=payload.confidence,
            source_ids=payload.source_ids,
            evidence_ids=payload.evidence_ids,
        ),
    )


@router.get("/relationships", response_model=list[RelationshipRead])
def list_relationships(
    investigation: Investigation = Depends(require_investigation),
    db: Session = Depends(get_db),
):
    return _list_for(db, Relationship, investigation.id)


@router.post("/events", response_model=EventRead, status_code=201)
def create_event(
    payload: EventCreate,
    investigation: Investigation = Depends(require_investigation),
    db: Session = Depends(get_db),
):
    if not amount_has_currency(payload.amount, payload.currency):
        raise _unprocessable("currency required when amount is set")
    return _persist(
        db,
        Event(
            investigation_id=investigation.id,
            event_type=payload.event_type,
            timestamp=payload.timestamp,
            location=payload.location,
            actors=payload.actors,
            entity_ids=payload.entity_ids,
            amount=payload.amount,
            currency=payload.currency,
            description=payload.description,
            source_ids=payload.source_ids,
            evidence_ids=payload.evidence_ids,
        ),
    )


@router.get("/events", response_model=list[EventRead])
def list_events(
    investigation: Investigation = Depends(require_investigation),
    db: Session = Depends(get_db),
):
    return _list_for(db, Event, investigation.id)


@router.post("/hypotheses", response_model=HypothesisRead, status_code=201)
def create_hypothesis(
    payload: HypothesisCreate,
    investigation: Investigation = Depends(require_investigation),
    db: Session = Depends(get_db),
):
    return _persist(
        db,
        Hypothesis(
            investigation_id=investigation.id,
            statement=payload.statement,
            type=payload.type,
            supporting_evidence=[],
            contradicting_evidence=[],
        ),
    )


@router.get("/hypotheses", response_model=list[HypothesisRead])
def list_hypotheses(
    investigation: Investigation = Depends(require_investigation),
    db: Session = Depends(get_db),
):
    return _list_for(db, Hypothesis, investigation.id)


@router.post("/ingest/file", response_model=DocumentRead)
def ingest_file(
    response: Response,
    investigation: Investigation = Depends(require_investigation),
    db: Session = Depends(get_db),
    file: UploadFile = File(...),
):
    content = _read_capped(file.file, MAX_UPLOAD_BYTES)
    document, created = ingest_bytes(
        db,
        investigation,
        filename=file.filename or "upload",
        content=content,
        mime_type=file.content_type,
        source_type="FILE",
    )
    response.status_code = 201 if created else 200
    return document


@router.post("/ingest/url", response_model=DocumentRead)
def ingest_url(
    payload: UrlIngest,
    response: Response,
    investigation: Investigation = Depends(require_investigation),
    db: Session = Depends(get_db),
):
    if not url_is_public_http(payload.url):
        raise _unprocessable("url is not a public http(s) source")
    try:
        content, mime_type = _fetch_public_url(payload.url)
    except (httpx.HTTPError, ValueError) as exc:
        raise _unprocessable(f"fetch failed: {exc}") from exc
    document, created = ingest_bytes(
        db,
        investigation,
        filename=_filename_from_url(payload.url),
        content=content,
        mime_type=mime_type,
        source_url=payload.url,
        source_type="WEB",
    )
    response.status_code = 201 if created else 200
    return document


@router.post("/extract", response_model=ExtractSummary)
def extract_graph(
    investigation: Investigation = Depends(require_investigation),
    db: Session = Depends(get_db),
):
    return extract_investigation(db, investigation)


@router.get("/search", response_model=SearchResponse)
def search_workspace(
    q: str = Query(..., min_length=1),
    type: str | None = None,
    schema: str | None = None,
    status: str | None = None,
    limit: int = Query(20, ge=1, le=100),
    investigation: Investigation = Depends(require_investigation),
    db: Session = Depends(get_db),
):
    return search_investigation(
        db,
        investigation.id,
        q,
        result_type=type,
        schema_filter=schema,
        status_filter=status,
        limit=limit,
    )


@router.get("/resolution/candidates")
def get_resolution_candidates(
    investigation: Investigation = Depends(require_investigation),
    db: Session = Depends(get_db),
):
    return find_resolution_candidates(db, investigation_id=investigation.id)


@router.post("/resolution/merge", response_model=EntityRead)
def post_merge_entities(
    payload: EntityMergeRequest,
    investigation: Investigation = Depends(require_investigation),
    db: Session = Depends(get_db),
):
    try:
        merged = merge_entities(
            db,
            investigation_id=investigation.id,
            source_entity_id=payload.source_entity_id,
            target_entity_id=payload.target_entity_id,
            method=payload.method,
            reason=payload.reason,
            reviewer="investigator",
            score=payload.score,
        )
        db.commit()
        return merged
    except ValueError as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/resolution/matches")
def get_resolution_matches(
    investigation: Investigation = Depends(require_investigation),
    db: Session = Depends(get_db),
):
    return list_merge_decisions(db, investigation.id)


@router.post("/resolution/unmerge", response_model=EntityRead)
def post_unmerge_entities(
    payload: EntityUnmergeRequest,
    investigation: Investigation = Depends(require_investigation),
    db: Session = Depends(get_db),
):
    try:
        restored = unmerge_entities(
            db,
            investigation_id=investigation.id,
            match_id=payload.match_id,
        )
        db.commit()
        return restored
    except ValueError as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/resolution/apply-identifiers")
def post_apply_identifier_merges(
    investigation: Investigation = Depends(require_investigation),
    db: Session = Depends(get_db),
):
    try:
        applied = apply_exact_identifier_merges(db, investigation.id)
        db.commit()
        return applied
    except ValueError as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/graph")
def get_graph(
    root_entity_id: UUID | None = None,
    max_hops: int | None = Query(None, ge=1, le=5),
    min_confidence: float | None = Query(None, ge=0.0, le=1.0),
    evidence_only: bool = False,
    predicate: str | None = None,
    as_of_date: datetime | None = None,
    investigation: Investigation = Depends(require_investigation),
    db: Session = Depends(get_db),
):
    return get_investigation_graph(
        db,
        investigation_id=investigation.id,
        root_entity_id=root_entity_id,
        max_hops=max_hops,
        min_confidence=min_confidence,
        evidence_only=evidence_only,
        predicate=predicate,
        as_of_date=as_of_date,
    )


@router.get("/graph/path")
def get_graph_path(
    source_id: UUID = Query(...),
    target_id: UUID = Query(...),
    investigation: Investigation = Depends(require_investigation),
    db: Session = Depends(get_db),
):
    path = find_shortest_path(
        db,
        investigation_id=investigation.id,
        source_id=source_id,
        target_id=target_id,
    )
    if not path:
        raise HTTPException(status_code=404, detail="No path found between entities")
    return path


@router.get("/timeline")
def get_timeline(
    entity_id: UUID | None = None,
    investigation: Investigation = Depends(require_investigation),
    db: Session = Depends(get_db),
):
    return get_investigation_timeline(
        db,
        investigation_id=investigation.id,
        entity_id=entity_id,
    )


@router.get("/contradictions")
def get_contradictions(
    investigation: Investigation = Depends(require_investigation),
    db: Session = Depends(get_db),
):
    return detect_contradictions(db, investigation_id=investigation.id)


@router.get("/financial/reconciliation")
def get_financial_reconciliation(
    entity_id: UUID = Query(...),
    investigation: Investigation = Depends(require_investigation),
    db: Session = Depends(get_db),
):
    try:
        return calculate_financial_reconciliation(
            db, investigation_id=investigation.id, entity_id=entity_id
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/financial/flows")
def get_financial_flows(
    threshold: int | None = Query(None, ge=0),
    investigation: Investigation = Depends(require_investigation),
    db: Session = Depends(get_db),
):
    return get_money_flows(db, investigation_id=investigation.id, threshold=threshold)


@router.get("/report")
def get_report(
    strict: bool = False,
    investigation: Investigation = Depends(require_investigation),
    db: Session = Depends(get_db),
):
    try:
        return generate_investigation_report(db, investigation_id=investigation.id, strict=strict)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/report/validate")
def post_validate_report(
    investigation: Investigation = Depends(require_investigation),
    db: Session = Depends(get_db),
):
    return validate_report_grounding(db, investigation_id=investigation.id)


lookup = APIRouter(prefix="/api", tags=["lookup"])


@lookup.get("/entities/{entity_id}", response_model=EntityRead)
def get_entity(entity_id: UUID, db: Session = Depends(get_db)):
    return _get_or_404(db, Entity, entity_id, "entity")


@lookup.get("/entities/{entity_id}/relationships", response_model=list[RelationshipRead])
def entity_relationships(entity_id: UUID, db: Session = Depends(get_db)):
    _get_or_404(db, Entity, entity_id, "entity")
    return list(
        db.scalars(
            select(Relationship).where(
                or_(Relationship.subject_id == entity_id, Relationship.object_id == entity_id)
            )
        ).all()
    )


@lookup.get("/documents/{document_id}", response_model=DocumentRead)
def get_document(document_id: UUID, db: Session = Depends(get_db)):
    return _get_or_404(db, Document, document_id, "document")


@lookup.get("/documents/{document_id}/chunks", response_model=list[ChunkRead])
def list_chunks(document_id: UUID, db: Session = Depends(get_db)):
    _get_or_404(db, Document, document_id, "document")
    return list(
        db.scalars(
            select(DocumentChunk)
            .where(DocumentChunk.document_id == document_id)
            .order_by(DocumentChunk.position)
        ).all()
    )


@lookup.get("/evidence/{evidence_id}", response_model=EvidenceRead)
def get_evidence(evidence_id: UUID, db: Session = Depends(get_db)):
    return _get_or_404(db, Evidence, evidence_id, "evidence")
