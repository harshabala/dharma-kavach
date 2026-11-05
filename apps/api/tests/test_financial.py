import pytest

from app.models.claim import Claim
from app.models.document import Document
from app.models.entity import Entity
from app.models.evidence import Evidence
from app.models.investigation import Investigation
from app.models.relationship import Relationship
from app.services.financial import calculate_financial_reconciliation, get_money_flows


@pytest.fixture
def test_investigation(db_session):
    inv = Investigation(name="Financial Investigation")
    db_session.add(inv)
    db_session.commit()
    return inv


def test_financial_reconciliation_net_worth_and_residual(db_session, test_investigation):
    # Entity Arun Kumar
    arun = Entity(
        investigation_id=test_investigation.id,
        schema="Person",
        canonical_name="Arun Kumar",
        aliases=[],
        properties={},
    )
    db_session.add(arun)
    db_session.flush()

    doc = Document(
        investigation_id=test_investigation.id,
        title="FinDocs",
        content_hash="fh",
        storage_uri="/tmp/f",
    )
    db_session.add(doc)
    db_session.flush()

    ev1 = Evidence(
        document_id=doc.id, quoted_span="Property purchased for 12 crore", char_start=0, char_end=32
    )
    ev2 = Evidence(
        document_id=doc.id, quoted_span="Home loan of 2 crore", char_start=33, char_end=53
    )
    ev3 = Evidence(
        document_id=doc.id, quoted_span="Documented salary 5 crore", char_start=54, char_end=79
    )
    db_session.add_all([ev1, ev2, ev3])
    db_session.flush()

    # Asset: 12 cr (120,000,000)
    c_asset = Claim(
        investigation_id=test_investigation.id,
        subject_entity_id=arun.id,
        predicate="asset",
        value="120000000",
        unit="INR",
        evidence_id=ev1.id,
    )
    # Liability: 2 cr (20,000,000)
    c_liab = Claim(
        investigation_id=test_investigation.id,
        subject_entity_id=arun.id,
        predicate="liability",
        value="20000000",
        unit="INR",
        evidence_id=ev2.id,
    )
    # Income: 5 cr (50,000,000)
    c_inc = Claim(
        investigation_id=test_investigation.id,
        subject_entity_id=arun.id,
        predicate="income",
        value="50000000",
        unit="INR",
        evidence_id=ev3.id,
    )
    db_session.add_all([c_asset, c_liab, c_inc])
    db_session.commit()

    recon = calculate_financial_reconciliation(db_session, test_investigation.id, entity_id=arun.id)
    assert recon["entity_name"] == "Arun Kumar"
    assert recon["total_assets"] == 120000000
    assert recon["total_liabilities"] == 20000000
    assert recon["net_worth"] == 100000000  # 12cr - 2cr = 10cr
    assert recon["documented_income"] == 50000000

    # Expected wealth = 5 cr (income) + 2 cr (borrowing) = 7 cr
    # Actual assets = 12 cr
    # Unreconciled residual = 12 cr - 7 cr = 5 cr
    assert recon["unreconciled_residual"] == 50000000
    assert recon["status"] == "UNRECONCILED_RESIDUAL"
    assert len(recon["evidence_references"]) == 3


def test_money_flows_and_circular_detection(db_session, test_investigation):
    e1 = Entity(
        investigation_id=test_investigation.id,
        schema="Person",
        canonical_name="P1",
        aliases=[],
        properties={},
    )
    e2 = Entity(
        investigation_id=test_investigation.id,
        schema="Company",
        canonical_name="C1",
        aliases=[],
        properties={},
    )
    e3 = Entity(
        investigation_id=test_investigation.id,
        schema="Company",
        canonical_name="C2",
        aliases=[],
        properties={},
    )
    db_session.add_all([e1, e2, e3])
    db_session.flush()

    # Circular flow: e1 -> e2 -> e3 -> e1
    r1 = Relationship(
        investigation_id=test_investigation.id,
        subject_id=e1.id,
        predicate="transferred",
        object_id=e2.id,
    )
    r2 = Relationship(
        investigation_id=test_investigation.id,
        subject_id=e2.id,
        predicate="transferred",
        object_id=e3.id,
    )
    r3 = Relationship(
        investigation_id=test_investigation.id,
        subject_id=e3.id,
        predicate="transferred",
        object_id=e1.id,
    )
    db_session.add_all([r1, r2, r3])
    db_session.commit()

    flows = get_money_flows(db_session, test_investigation.id)
    assert len(flows["flows"]) == 3
    assert len(flows["circular_flows"]) >= 1


def test_financial_api_endpoints(client, db_session, test_investigation):
    e = Entity(
        investigation_id=test_investigation.id,
        schema="Person",
        canonical_name="Fin Target",
        aliases=[],
        properties={},
    )
    db_session.add(e)
    db_session.commit()

    # GET reconciliation
    res_rec = client.get(
        f"/api/investigations/{test_investigation.id}/financial/reconciliation?entity_id={e.id}"
    )
    assert res_rec.status_code == 200
    assert res_rec.json()["entity_name"] == "Fin Target"

    # GET flows
    res_flow = client.get(f"/api/investigations/{test_investigation.id}/financial/flows")
    assert res_flow.status_code == 200
    assert "flows" in res_flow.json()


def test_financial_denomination_multipliers(db_session, test_investigation):
    e = Entity(
        investigation_id=test_investigation.id,
        schema="Person",
        canonical_name="Crore Holder",
        aliases=[],
        properties={},
    )
    db_session.add(e)
    db_session.flush()

    # 4 Crore asset and 50 Lakh liability
    c1 = Claim(
        investigation_id=test_investigation.id,
        subject_entity_id=e.id,
        predicate="asset",
        value="4",
        unit="Crore",
    )
    c2 = Claim(
        investigation_id=test_investigation.id,
        subject_entity_id=e.id,
        predicate="liability",
        value="50",
        unit="Lakh",
    )
    db_session.add_all([c1, c2])
    db_session.commit()

    recon = calculate_financial_reconciliation(db_session, test_investigation.id, entity_id=e.id)
    assert recon["total_assets"] == 40000000
    assert recon["total_liabilities"] == 5000000
    assert recon["net_worth"] == 35000000
