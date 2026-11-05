import pytest

from app.models.claim import Claim
from app.models.document import Document
from app.models.entity import Entity
from app.models.evidence import Evidence
from app.models.investigation import Investigation
from app.models.relationship import Relationship
from app.models.source import Source
from app.services.report import generate_investigation_report, validate_report_grounding


@pytest.fixture
def test_investigation(db_session):
    inv = Investigation(
        name="Report Test Case",
        description="Forensic investigation into offshore assets",
        target_entities=["Arun Kumar"],
    )
    db_session.add(inv)
    db_session.commit()
    return inv


def test_generate_report_markdown_and_html(db_session, test_investigation):
    # Setup grounded evidence, claims, entities
    e1 = Entity(
        investigation_id=test_investigation.id,
        schema="Person",
        canonical_name="Arun Kumar",
        aliases=["A. Kumar"],
        properties={},
    )
    e2 = Entity(
        investigation_id=test_investigation.id,
        schema="Company",
        canonical_name="AK Holdings",
        aliases=[],
        properties={},
    )
    db_session.add_all([e1, e2])
    db_session.flush()

    src = Source(
        investigation_id=test_investigation.id,
        url="https://example.com/sec",
        source_type="REGISTRY",
    )
    db_session.add(src)
    db_session.flush()

    doc = Document(
        investigation_id=test_investigation.id,
        source_id=src.id,
        title="Filing 2021",
        content_hash="h1",
        storage_uri="/tmp/f1",
    )
    db_session.add(doc)
    db_session.flush()

    ev = Evidence(
        document_id=doc.id,
        quoted_span="Arun Kumar is the sole director of AK Holdings",
        char_start=0,
        char_end=48,
    )
    db_session.add(ev)
    db_session.flush()

    cl = Claim(
        investigation_id=test_investigation.id,
        subject_entity_id=e1.id,
        predicate="directorOf",
        object_entity_id=e2.id,
        evidence_id=ev.id,
        confidence=1.0,
    )
    db_session.add(cl)

    rel = Relationship(
        investigation_id=test_investigation.id,
        subject_id=e1.id,
        predicate="directorOf",
        object_id=e2.id,
        evidence_ids=[str(ev.id)],
    )
    db_session.add(rel)
    db_session.commit()

    report = generate_investigation_report(db_session, test_investigation.id)
    assert report["investigation_title"] == "Report Test Case"
    assert "Executive Findings" in report["markdown"]
    assert "Arun Kumar" in report["markdown"]
    assert "AK Holdings" in report["markdown"]
    assert "directorOf" in report["markdown"]
    assert "Arun Kumar is the sole director of AK Holdings" in report["markdown"]
    assert "<html" in report["html"]
    assert report["citation_coverage_pct"] == 100.0


def test_validate_report_grounding_flags_unsupported_claim(db_session, test_investigation):
    e1 = Entity(
        investigation_id=test_investigation.id,
        schema="Person",
        canonical_name="Suspect X",
        aliases=[],
        properties={},
    )
    db_session.add(e1)
    db_session.flush()

    # Claim with NO evidence
    unsupported_claim = Claim(
        investigation_id=test_investigation.id,
        subject_entity_id=e1.id,
        predicate="allegedBribe",
        value="50000000",
        evidence_id=None,
    )
    db_session.add(unsupported_claim)
    db_session.commit()

    validation = validate_report_grounding(db_session, test_investigation.id)
    assert validation["is_valid"] is False
    assert len(validation["unsupported_claims"]) == 1
    assert validation["unsupported_claims"][0]["claim_id"] == str(unsupported_claim.id)


def test_report_api_endpoints(client, db_session, test_investigation):
    # GET /report
    res = client.get(f"/api/investigations/{test_investigation.id}/report")
    assert res.status_code == 200
    data = res.json()
    assert "markdown" in data
    assert "html" in data

    # POST /report/validate
    res_val = client.post(f"/api/investigations/{test_investigation.id}/report/validate")
    assert res_val.status_code == 200
    val_data = res_val.json()
    assert "citation_coverage_pct" in val_data


def test_generate_report_strict_mode_fails_on_unsupported_claim(db_session, test_investigation):
    e1 = Entity(
        investigation_id=test_investigation.id,
        schema="Person",
        canonical_name="Suspect Z",
        aliases=[],
        properties={},
    )
    db_session.add(e1)
    db_session.flush()

    c = Claim(
        investigation_id=test_investigation.id,
        subject_entity_id=e1.id,
        predicate="unsupportedAllegation",
        value="1000000",
        evidence_id=None,
    )
    db_session.add(c)
    db_session.commit()

    with pytest.raises(ValueError, match="Report validation failed"):
        generate_investigation_report(db_session, test_investigation.id, strict=True)
