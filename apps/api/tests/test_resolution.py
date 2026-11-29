import pytest

from app.models.claim import Claim
from app.models.entity import Entity, EntityIdentifier
from app.models.evidence import Evidence
from app.models.investigation import Investigation
from app.services.graph import get_investigation_graph
from app.services.graph_extract import _upsert_entity
from app.services.resolution import (
    apply_exact_identifier_merges,
    find_resolution_candidates,
    list_merge_decisions,
    merge_entities,
    normalize_entity_name,
    unmerge_entities,
)


@pytest.fixture
def test_investigation(db_session):
    inv = Investigation(name="Test Investigation")
    db_session.add(inv)
    db_session.commit()
    return inv


def test_normalize_entity_name():
    assert normalize_entity_name("Mr. Arun Kumar, Pvt. Ltd.") == "arun kumar"
    assert normalize_entity_name("  M/S AK Holdings Limited  ") == "ak holdings"
    assert normalize_entity_name("Shri Rajesh Sharma") == "rajesh sharma"


def test_find_resolution_candidates_exact_identifier(db_session, test_investigation):
    e1 = Entity(
        investigation_id=test_investigation.id,
        schema="Person",
        canonical_name="Arun Kumar",
        aliases=[],
        properties={},
    )
    e2 = Entity(
        investigation_id=test_investigation.id,
        schema="Person",
        canonical_name="A. Kumar",
        aliases=[],
        properties={},
    )
    db_session.add_all([e1, e2])
    db_session.flush()

    i1 = EntityIdentifier(entity_id=e1.id, scheme="pan", value="ABCDE1234F")
    i2 = EntityIdentifier(entity_id=e2.id, scheme="pan", value="ABCDE1234F")
    db_session.add_all([i1, i2])
    db_session.commit()

    candidates = find_resolution_candidates(db_session, test_investigation.id)
    assert len(candidates) >= 1
    top = candidates[0]
    assert top["score"] == 1.0
    assert top["method"] == "EXACT_IDENTIFIER"
    assert {top["entity_a_id"], top["entity_b_id"]} == {e1.id, e2.id}


def test_find_resolution_candidates_fuzzy_name(db_session, test_investigation):
    e1 = Entity(
        investigation_id=test_investigation.id,
        schema="Company",
        canonical_name="AK Holdings Private Limited",
        aliases=[],
        properties={},
    )
    e2 = Entity(
        investigation_id=test_investigation.id,
        schema="Company",
        canonical_name="AK Holdings Pvt Ltd",
        aliases=[],
        properties={},
    )
    db_session.add_all([e1, e2])
    db_session.commit()

    candidates = find_resolution_candidates(db_session, test_investigation.id)
    assert len(candidates) >= 1
    match = next(c for c in candidates if {c["entity_a_id"], c["entity_b_id"]} == {e1.id, e2.id})
    assert match["score"] >= 0.9
    assert match["method"] in ["EXACT_NAME_NORMALIZED", "NAME_SIMILARITY"]


def test_merge_entities(db_session, test_investigation):
    e_source = Entity(
        investigation_id=test_investigation.id,
        schema="Person",
        canonical_name="A. Kumar",
        aliases=[],
        properties={"notes": "from source A"},
    )
    e_target = Entity(
        investigation_id=test_investigation.id,
        schema="Person",
        canonical_name="Arun Kumar",
        aliases=[],
        properties={"notes": "from primary source"},
    )
    db_session.add_all([e_source, e_target])
    db_session.flush()

    id1 = EntityIdentifier(entity_id=e_source.id, scheme="voter_id", value="VOT123")
    id2 = EntityIdentifier(entity_id=e_target.id, scheme="pan", value="ABCDE1234F")
    db_session.add_all([id1, id2])
    db_session.commit()

    from app.models.document import Document

    doc = Document(
        investigation_id=test_investigation.id,
        title="test.txt",
        mime_type="text/plain",
        content_hash="abc123hash",
        storage_uri="/tmp/test.txt",
    )
    db_session.add(doc)
    db_session.flush()

    ev = Evidence(
        document_id=doc.id,
        quoted_span="A. Kumar is director",
        char_start=0,
        char_end=20,
    )
    db_session.add(ev)
    db_session.commit()

    cl = Claim(
        investigation_id=test_investigation.id,
        subject_entity_id=e_source.id,
        predicate="isDirector",
        evidence_id=ev.id,
    )
    db_session.add(cl)
    db_session.commit()

    # Execute merge
    merged_target = merge_entities(
        db_session,
        investigation_id=test_investigation.id,
        source_entity_id=e_source.id,
        target_entity_id=e_target.id,
    )

    assert merged_target.id == e_target.id
    assert "A. Kumar" in merged_target.aliases
    idents = {i.scheme: i.value for i in merged_target.identifiers}
    assert idents.get("voter_id") == "VOT123"
    assert idents.get("pan") == "ABCDE1234F"

    # Verify claim re-pointed to target
    db_session.refresh(cl)
    assert cl.subject_entity_id == e_target.id

    # Verify source entity was removed
    db_session.expire_all()
    assert db_session.get(Entity, e_source.id) is None


def test_resolution_api_endpoints(client, db_session, test_investigation):
    e1 = Entity(
        investigation_id=test_investigation.id,
        schema="Person",
        canonical_name="Vikram Seth",
        aliases=[],
        properties={},
    )
    e2 = Entity(
        investigation_id=test_investigation.id,
        schema="Person",
        canonical_name="V. Seth",
        aliases=[],
        properties={},
    )
    db_session.add_all([e1, e2])
    db_session.flush()

    id1 = EntityIdentifier(entity_id=e1.id, scheme="pan", value="VSET1234K")
    id2 = EntityIdentifier(entity_id=e2.id, scheme="pan", value="VSET1234K")
    db_session.add_all([id1, id2])
    db_session.commit()

    # Test candidate endpoint
    res = client.get(f"/api/investigations/{test_investigation.id}/resolution/candidates")
    assert res.status_code == 200
    data = res.json()
    assert len(data) >= 1
    assert data[0]["method"] == "EXACT_IDENTIFIER"

    # Test merge endpoint
    merge_payload = {
        "source_entity_id": str(e2.id),
        "target_entity_id": str(e1.id),
    }
    res_merge = client.post(
        f"/api/investigations/{test_investigation.id}/resolution/merge",
        json=merge_payload,
    )
    assert res_merge.status_code == 200
    merged = res_merge.json()
    assert merged["canonical_name"] == "Vikram Seth"
    assert "V. Seth" in merged["aliases"]

    listed = client.get(f"/api/investigations/{test_investigation.id}/resolution/matches")
    assert listed.status_code == 200
    recorded = listed.json()
    assert recorded[0]["reason"]
    assert recorded[0]["decision"] == "merged"

    undone = client.post(
        f"/api/investigations/{test_investigation.id}/resolution/unmerge",
        json={"match_id": recorded[0]["id"]},
    )
    assert undone.status_code == 200
    assert undone.json()["canonical_name"] == "V. Seth"


def test_merge_is_explained_and_reversible(db_session, test_investigation):
    company = Entity(
        investigation_id=test_investigation.id,
        schema="Company",
        canonical_name="AK Holdings",
        aliases=[],
        properties={},
    )
    source = Entity(
        investigation_id=test_investigation.id,
        schema="Person",
        canonical_name="A. Kumar",
        aliases=["Arun K."],
        properties={"notes": "filing"},
    )
    target = Entity(
        investigation_id=test_investigation.id,
        schema="Person",
        canonical_name="Arun Kumar",
        aliases=[],
        properties={"notes": "primary"},
    )
    db_session.add_all([company, source, target])
    db_session.flush()
    db_session.add(EntityIdentifier(entity_id=source.id, scheme="pan", value="ABCDE1234F"))
    db_session.flush()

    claim = Claim(
        investigation_id=test_investigation.id,
        subject_entity_id=source.id,
        predicate="director_of",
        object_entity_id=company.id,
    )
    db_session.add(claim)
    db_session.commit()

    merge_entities(
        db_session,
        investigation_id=test_investigation.id,
        source_entity_id=source.id,
        target_entity_id=target.id,
        method="EXACT_IDENTIFIER",
        reason="Shared PAN: ABCDE1234F",
        reviewer="investigator",
    )
    db_session.commit()

    nodes = get_investigation_graph(db_session, test_investigation.id)["nodes"]
    names = {node["canonical_name"] for node in nodes}
    assert "A. Kumar" not in names
    assert "Arun Kumar" in names
    assert len([node for node in nodes if node["schema"] == "Person"]) == 1

    decisions = list_merge_decisions(db_session, test_investigation.id)
    assert len(decisions) == 1
    decision = decisions[0]
    assert decision["decision"] == "merged"
    assert decision["method"] == "EXACT_IDENTIFIER"
    assert decision["reason"] == "Shared PAN: ABCDE1234F"
    assert decision["reviewer"] == "investigator"
    assert decision["entity_a_name"] == "A. Kumar"
    assert decision["entity_b_name"] == "Arun Kumar"

    restored = unmerge_entities(
        db_session,
        investigation_id=test_investigation.id,
        match_id=decision["id"],
    )
    db_session.commit()

    assert restored.id == source.id
    assert restored.canonical_name == "A. Kumar"
    assert db_session.get(Entity, source.id) is not None
    db_session.refresh(claim)
    assert claim.subject_entity_id == source.id
    idents = {row.scheme: row.value for row in restored.identifiers}
    assert idents["pan"] == "ABCDE1234F"

    restored_names = {
        node["canonical_name"]
        for node in get_investigation_graph(db_session, test_investigation.id)["nodes"]
    }
    assert {"A. Kumar", "Arun Kumar", "AK Holdings"} <= restored_names
    reversed_decision = list_merge_decisions(db_session, test_investigation.id)[0]
    assert reversed_decision["decision"] == "reversed"


def test_exact_identifier_is_one_node_and_similar_names_are_not(db_session, test_investigation):
    primary = Entity(
        investigation_id=test_investigation.id,
        schema="Company",
        canonical_name="AK Holdings Private Limited",
        aliases=[],
        properties={},
    )
    duplicate = Entity(
        investigation_id=test_investigation.id,
        schema="Company",
        canonical_name="A K Holdings",
        aliases=[],
        properties={},
    )
    person_a = Entity(
        investigation_id=test_investigation.id,
        schema="Person",
        canonical_name="Rajesh Sharma",
        aliases=[],
        properties={},
    )
    person_b = Entity(
        investigation_id=test_investigation.id,
        schema="Person",
        canonical_name="Rajesh Sharman",
        aliases=[],
        properties={},
    )
    db_session.add_all([primary, duplicate, person_a, person_b])
    db_session.flush()
    db_session.add_all(
        [
            EntityIdentifier(entity_id=primary.id, scheme="cin", value="U12345KA2020PTC000111"),
            EntityIdentifier(entity_id=duplicate.id, scheme="cin", value="U12345KA2020PTC000111"),
        ]
    )
    db_session.commit()

    matches = apply_exact_identifier_merges(db_session, test_investigation.id)
    db_session.commit()

    assert len(matches) == 1
    assert matches[0]["method"] == "EXACT_IDENTIFIER"
    assert "CIN" in matches[0]["reason"]
    company_nodes = [
        node
        for node in get_investigation_graph(db_session, test_investigation.id)["nodes"]
        if node["schema"] == "Company"
    ]
    assert len(company_nodes) == 1
    kept_names = {company_nodes[0]["canonical_name"], *company_nodes[0]["aliases"]}
    assert kept_names >= {"AK Holdings Private Limited", "A K Holdings"}
    person_names = {
        node["canonical_name"]
        for node in get_investigation_graph(db_session, test_investigation.id)["nodes"]
        if node["schema"] == "Person"
    }
    assert person_names == {"Rajesh Sharma", "Rajesh Sharman"}


def test_known_alias_resolves_to_the_same_entity(db_session, test_investigation):
    known = Entity(
        investigation_id=test_investigation.id,
        schema="Person",
        canonical_name="Arun Kumar",
        aliases=["A. Kumar"],
        properties={},
    )
    db_session.add(known)
    db_session.commit()

    resolved = _upsert_entity(db_session, test_investigation.id, "A. Kumar")
    assert resolved.id == known.id

    similar = _upsert_entity(db_session, test_investigation.id, "Arun Kumarr")
    assert similar.id != known.id
