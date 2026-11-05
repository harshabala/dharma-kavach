def _case(client):
    return client.post("/api/investigations", json={"name": "Ingest case"}).json()


def test_file_ingest_stores_hash_and_text(client):
    case = _case(client)
    response = client.post(
        f"/api/investigations/{case['id']}/ingest/file",
        files={"file": ("note.txt", b"Arun Kumar owns Property X.", "text/plain")},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["content_hash"]
    assert len(body["content_hash"]) == 64
    assert body["extraction_status"] == "COMPLETE"
    chunks = client.get(f"/api/documents/{body['id']}/chunks")
    assert chunks.status_code == 200
    texts = " ".join(row["text"] for row in chunks.json())
    assert "Arun Kumar owns Property X" in texts


def test_same_file_ingested_twice_is_one_document(client):
    case = _case(client)
    payload = {"file": ("dup.txt", b"identical payload", "text/plain")}
    first = client.post(f"/api/investigations/{case['id']}/ingest/file", files=payload)
    second = client.post(f"/api/investigations/{case['id']}/ingest/file", files=payload)
    assert first.status_code == 201
    assert second.status_code == 200
    assert first.json()["id"] == second.json()["id"]
    listed = client.get(f"/api/investigations/{case['id']}/documents")
    assert len(listed.json()) == 1


def test_html_ingest_preserves_paragraph_text(client):
    case = _case(client)
    html = b"<html><body><h1>Affidavit</h1><p>Director of AK Holdings.</p></body></html>"
    response = client.post(
        f"/api/investigations/{case['id']}/ingest/file",
        files={"file": ("page.html", html, "text/html")},
    )
    assert response.status_code == 201
    chunks = client.get(f"/api/documents/{response.json()['id']}/chunks").json()
    joined = " ".join(row["text"] for row in chunks)
    assert "Director of AK Holdings" in joined
    assert "<html>" not in joined


def test_url_ingest_rejects_localhost(client):
    case = _case(client)
    response = client.post(
        f"/api/investigations/{case['id']}/ingest/url",
        json={"url": "http://127.0.0.1/secret"},
    )
    assert response.status_code == 422


def test_same_url_different_bytes_creates_new_source_version(db_session, tmp_path, monkeypatch):
    from sqlalchemy import select

    from app.config import settings
    from app.models.investigation import Investigation
    from app.models.source import Source, SourceVersion
    from app.services.ingest import ingest_bytes

    monkeypatch.setattr(settings, "object_storage_dir", str(tmp_path))
    inv = Investigation(name="Version case")
    db_session.add(inv)
    db_session.commit()

    url = "https://example.com/report.html"
    doc1, created1 = ingest_bytes(
        db_session,
        inv,
        filename="report.html",
        content=b"First version of report",
        mime_type="text/html",
        source_url=url,
        source_type="WEB",
    )
    assert created1 is True

    doc2, created2 = ingest_bytes(
        db_session,
        inv,
        filename="report.html",
        content=b"Second version of report with new content",
        mime_type="text/html",
        source_url=url,
        source_type="WEB",
    )
    assert created2 is True
    assert doc1.id != doc2.id
    assert doc1.source_id == doc2.source_id

    sources = list(
        db_session.scalars(select(Source).where(Source.investigation_id == inv.id)).all()
    )
    assert len(sources) == 1
    versions = list(
        db_session.scalars(
            select(SourceVersion)
            .where(SourceVersion.source_id == sources[0].id)
            .order_by(SourceVersion.version.asc())
        ).all()
    )
    assert len(versions) == 2
    assert versions[0].version == 1
    assert versions[1].version == 2
    assert doc1.source_version_id == versions[0].id
    assert doc2.source_version_id == versions[1].id
