from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.config import settings
from app.models.document import Document, DocumentChunk
from app.models.investigation import Investigation
from app.models.source import Source, SourceVersion
from app.services.extract import chunk_text, extract_text


def sha256_hex(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def _store_raw(content_hash: str, filename: str, content: bytes) -> str:
    root = Path(settings.object_storage_dir)
    dest_dir = root / content_hash[:2] / content_hash
    dest_dir.mkdir(parents=True, exist_ok=True)
    safe_name = Path(filename).name or "blob"
    dest = dest_dir / safe_name
    dest.write_bytes(content)
    return str(dest)


def ingest_bytes(
    db: Session,
    investigation: Investigation,
    *,
    filename: str,
    content: bytes,
    mime_type: str | None,
    source_url: str | None = None,
    source_type: str = "FILE",
) -> tuple[Document, bool]:
    digest = sha256_hex(content)
    existing = db.scalar(
        select(Document).where(
            Document.investigation_id == investigation.id,
            Document.content_hash == digest,
        )
    )
    if existing is not None:
        return existing, False

    storage_uri = _store_raw(digest, filename, content)
    parsed = urlparse(source_url) if source_url else None
    retrieved_at = datetime.now(timezone.utc)

    source: Source | None = None
    if source_url:
        source = db.scalar(
            select(Source)
            .where(
                Source.investigation_id == investigation.id,
                or_(Source.url == source_url, Source.canonical_url == source_url),
            )
            .order_by(Source.created_at.asc())
        )

    if source is not None:
        max_v = (
            db.scalar(
                select(func.max(SourceVersion.version)).where(SourceVersion.source_id == source.id)
            )
            or 0
        )
        version_num = max_v + 1
        source.content_hash = digest
        source.retrieved_at = retrieved_at
    else:
        version_num = 1
        source = Source(
            investigation_id=investigation.id,
            url=source_url,
            canonical_url=source_url,
            domain=parsed.hostname if parsed else None,
            source_type=source_type,
            primary_source=True,
            content_hash=digest,
            retrieved_at=retrieved_at,
            reliability_dimensions={},
        )
        db.add(source)
        db.flush()

    version = SourceVersion(
        source_id=source.id,
        version=version_num,
        content_hash=digest,
        retrieved_at=retrieved_at,
        http_headers={},
        storage_uri=storage_uri,
    )
    db.add(version)
    db.flush()

    text, error = extract_text(content, mime_type, filename)
    document = Document(
        investigation_id=investigation.id,
        source_id=source.id,
        source_version_id=version.id,
        title=filename,
        document_type=_document_type(filename, mime_type),
        mime_type=mime_type,
        content_hash=digest,
        storage_uri=storage_uri,
        retrieved_at=retrieved_at,
        extraction_status="FAILED" if error else "COMPLETE",
        extraction_error=error,
    )
    db.add(document)
    db.flush()
    if text and not error:
        for chunk in chunk_text(text):
            db.add(
                DocumentChunk(
                    document_id=document.id,
                    page=chunk["page"],
                    paragraph=chunk["paragraph"],
                    position=chunk["position"],
                    text=chunk["text"],
                    extra={},
                )
            )
    db.commit()
    db.refresh(document)
    return document, True


def _document_type(filename: str, mime_type: str | None) -> str:
    name = filename.lower()
    if name.endswith(".pdf") or mime_type == "application/pdf":
        return "PDF"
    if name.endswith((".html", ".htm")) or (mime_type or "").startswith("text/html"):
        return "HTML"
    return "TEXT"
