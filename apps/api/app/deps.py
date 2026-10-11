from uuid import UUID

from fastapi import Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.investigation import Investigation


def require_investigation(
    investigation_id: UUID, db: Session = Depends(get_db)
) -> Investigation:
    row = db.get(Investigation, investigation_id)
    if row is None:
        raise HTTPException(status_code=404, detail="investigation not found")
    return row
