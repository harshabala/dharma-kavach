import pytest

from app.models.claim import Claim
from app.models.document import Document
from app.models.entity import Entity
from app.models.evidence import Evidence
from app.models.investigation import Investigation
from app.models.source import Source
from app.services.contradiction import detect_contradictions


@pytest.fixture
def test_investigation(db_session):
    inv = Investigation(name="Contradiction Investigation")
    db_session.add(inv)
    db_session.commit()
    return inv


def test_detect_direct_value_contradiction(db_session, test_investigation):
    # Entity: Property X
    prop = Entity(
        investigation_id=test_investigation.id,
        schema="Property",
        canonical_name="Property X",
        aliases=[],
        properties={},
    )
    db_session.add(prop)
    db_session.flush()

    # Two independent sources and documents
    src1 = Source(
        investigation_id=test_investigation.id,
        url="https://registry.gov/doc1",
        source_type="REGISTRY",
    )
    src2 = Source(
        investigation_id=test_investigation.id, url="https://news.com/report1", source_type="NEWS"
    )
    db_session.add_all([src1, src2])
    db_session.flush()

    doc1 = Document(
        investigation_id=test_investigation.id,
        source_id=src1.id,
        title="Doc1",
        content_hash="hash1",
        storage_uri="/tmp/doc1",
    )
    doc2 = Document(
        investigation_id=test_investigation.id,
        source_id=src2.id,
        title="Doc2",
        content_hash="hash2",
        storage_uri="/tmp/doc2",
    )
    db_session.add_all([doc1, doc2])
    db_session.flush()

    ev1 = Evidence(
        document_id=doc1.id,
        quoted_span="Property X purchased for 4 crore",
        char_start=0,
        char_end=32,
    )
    ev2 = Evidence(
        document_id=doc2.id,
        quoted_span="Property X purchased for 12 crore",
        char_start=0,
        char_end=33,
    )
    db_session.add_all([ev1, ev2])
    db_session.flush()

    # Conflicting claims: same subject, same predicate, different value
    c1 = Claim(
        investigation_id=test_investigation.id,
        subject_entity_id=prop.id,
        predicate="valuation",
        value="40000000",
        unit="INR",
        source_id=src1.id,
        evidence_id=ev1.id,
        extra={"valuation_type": "reported_value"},
    )
    c2 = Claim(
        investigation_id=test_investigation.id,
        subject_entity_id=prop.id,
        predicate="valuation",
        value="120000000",
        unit="INR",
        source_id=src2.id,
        evidence_id=ev2.id,
        extra={"valuation_type": "reported_value"},
    )
    db_session.add_all([c1, c2])
    db_session.commit()

    contradictions = detect_contradictions(db_session, test_investigation.id)
    assert len(contradictions) >= 1
    c = contradictions[0]
    assert c["type"] == "DIRECT_CONTRADICTION"
    assert c["subject_name"] == "Property X"
    assert c["predicate"] == "valuation"
    assert {c["claim_a"]["value"], c["claim_b"]["value"]} == {"40000000", "120000000"}


def test_semantic_difference_not_contradiction(db_session, test_investigation):
    prop = Entity(
        investigation_id=test_investigation.id,
        schema="Property",
        canonical_name="Property Y",
        aliases=[],
        properties={},
    )
    db_session.add(prop)
    db_session.flush()

    src1 = Source(
        investigation_id=test_investigation.id,
        url="https://registry.gov/doc1",
        source_type="REGISTRY",
    )
    src2 = Source(
        investigation_id=test_investigation.id, url="https://news.com/report1", source_type="NEWS"
    )
    db_session.add_all([src1, src2])
    db_session.flush()

    doc1 = Document(
        investigation_id=test_investigation.id,
        source_id=src1.id,
        title="Doc1",
        content_hash="h1",
        storage_uri="/tmp/d1",
    )
    doc2 = Document(
        investigation_id=test_investigation.id,
        source_id=src2.id,
        title="Doc2",
        content_hash="h2",
        storage_uri="/tmp/d2",
    )
    db_session.add_all([doc1, doc2])
    db_session.flush()

    ev1 = Evidence(
        document_id=doc1.id, quoted_span="Registry value 4 crore", char_start=0, char_end=22
    )
    ev2 = Evidence(
        document_id=doc2.id, quoted_span="Market value 12 crore", char_start=0, char_end=21
    )
    db_session.add_all([ev1, ev2])
    db_session.flush()

    # One is registered_value, the other is market_value
    c1 = Claim(
        investigation_id=test_investigation.id,
        subject_entity_id=prop.id,
        predicate="valuation",
        value="40000000",
        unit="INR",
        source_id=src1.id,
        evidence_id=ev1.id,
        extra={"valuation_type": "registered_value"},
    )
    c2 = Claim(
        investigation_id=test_investigation.id,
        subject_entity_id=prop.id,
        predicate="valuation",
        value="120000000",
        unit="INR",
        source_id=src2.id,
        evidence_id=ev2.id,
        extra={"valuation_type": "market_value"},
    )
    db_session.add_all([c1, c2])
    db_session.commit()

    items = detect_contradictions(db_session, test_investigation.id)
    assert len(items) >= 1
    # Should be classified as SEMANTIC_DIFFERENCE rather than DIRECT_CONTRADICTION
    diff = next(i for i in items if i["subject_name"] == "Property Y")
    assert diff["type"] == "SEMANTIC_DIFFERENCE"


def test_contradiction_api_endpoint(client, db_session, test_investigation):
    res = client.get(f"/api/investigations/{test_investigation.id}/contradictions")
    assert res.status_code == 200
    assert isinstance(res.json(), list)


def test_different_objects_do_not_contradict(db_session, test_investigation):
    owner = Entity(
        investigation_id=test_investigation.id,
        schema="Person",
        canonical_name="Owner",
        aliases=[],
        properties={},
    )
    prop1 = Entity(
        investigation_id=test_investigation.id,
        schema="Property",
        canonical_name="Villa A",
        aliases=[],
        properties={},
    )
    prop2 = Entity(
        investigation_id=test_investigation.id,
        schema="Property",
        canonical_name="Apartment B",
        aliases=[],
        properties={},
    )
    db_session.add_all([owner, prop1, prop2])
    db_session.flush()

    # Owner purchased Villa A for 4 Cr and Apartment B for 12 Cr
    c1 = Claim(
        investigation_id=test_investigation.id,
        subject_entity_id=owner.id,
        predicate="purchased",
        object_entity_id=prop1.id,
        value="40000000",
        unit="INR",
    )
    c2 = Claim(
        investigation_id=test_investigation.id,
        subject_entity_id=owner.id,
        predicate="purchased",
        object_entity_id=prop2.id,
        value="120000000",
        unit="INR",
    )
    db_session.add_all([c1, c2])
    db_session.commit()

    items = detect_contradictions(db_session, test_investigation.id)
    # Different objects must NOT be flagged as contradictions
    assert len(items) == 0
