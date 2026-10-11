from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.claim import Claim
from app.models.document import Document
from app.models.entity import Entity
from app.models.evidence import Evidence
from app.models.investigation import Investigation
from app.schemas.investigation import InvestigationCreate, InvestigationRead, InvestigationUpdate

router = APIRouter(prefix="/api/investigations", tags=["investigations"])


def _counts(db: Session, investigation_id: UUID) -> tuple[int, int, int]:
    entity_count = db.scalar(
        select(func.count()).select_from(Entity).where(Entity.investigation_id == investigation_id)
    )
    claim_count = db.scalar(
        select(func.count()).select_from(Claim).where(Claim.investigation_id == investigation_id)
    )
    evidence_count = db.scalar(
        select(func.count())
        .select_from(Evidence)
        .join(Document, Evidence.document_id == Document.id)
        .where(Document.investigation_id == investigation_id)
    )
    return int(evidence_count or 0), int(entity_count or 0), int(claim_count or 0)


def _to_read(db: Session, row: Investigation) -> InvestigationRead:
    evidence_count, entity_count, claim_count = _counts(db, row.id)
    return InvestigationRead(
        id=row.id,
        name=row.name,
        description=row.description,
        status=row.status,
        target_entities=row.target_entities or [],
        research_questions=row.research_questions or [],
        open_questions=row.open_questions or [],
        created_at=row.created_at,
        updated_at=row.updated_at,
        evidence_count=evidence_count,
        entity_count=entity_count,
        claim_count=claim_count,
    )


@router.post("", response_model=InvestigationRead, status_code=201)
def create_investigation(payload: InvestigationCreate, db: Session = Depends(get_db)):
    row = Investigation(
        name=payload.name.strip(),
        description=payload.description,
        target_entities=payload.target_entities,
        research_questions=payload.research_questions,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return _to_read(db, row)


@router.get("", response_model=list[InvestigationRead])
def list_investigations(db: Session = Depends(get_db)):
    rows = db.scalars(select(Investigation).order_by(Investigation.updated_at.desc())).all()
    return [_to_read(db, row) for row in rows]


@router.get("/{investigation_id}", response_model=InvestigationRead)
def get_investigation(investigation_id: UUID, db: Session = Depends(get_db)):
    row = db.get(Investigation, investigation_id)
    if row is None:
        raise HTTPException(status_code=404, detail="investigation not found")
    return _to_read(db, row)


@router.patch("/{investigation_id}", response_model=InvestigationRead)
def update_investigation(
    investigation_id: UUID, payload: InvestigationUpdate, db: Session = Depends(get_db)
):
    row = db.get(Investigation, investigation_id)
    if row is None:
        raise HTTPException(status_code=404, detail="investigation not found")
    data = payload.model_dump(exclude_unset=True)
    if "status" in data and data["status"] is not None:
        data["status"] = (
            data["status"].value if hasattr(data["status"], "value") else data["status"]
        )
    if "name" in data and data["name"] is not None:
        data["name"] = data["name"].strip()
    for key, value in data.items():
        setattr(row, key, value)
    db.commit()
    db.refresh(row)
    return _to_read(db, row)
