from datetime import datetime, timezone

import pytest

from app.models.entity import Entity
from app.models.event import Event
from app.models.investigation import Investigation
from app.models.relationship import Relationship
from app.services.graph import (
    find_shortest_path,
    get_investigation_graph,
    get_investigation_timeline,
)


@pytest.fixture
def test_investigation(db_session):
    inv = Investigation(name="Graph Investigation")
    db_session.add(inv)
    db_session.commit()
    return inv


def test_graph_traversal_and_filters(db_session, test_investigation):
    # A -> B -> C -> D
    eA = Entity(
        investigation_id=test_investigation.id,
        schema="Person",
        canonical_name="A",
        aliases=[],
        properties={},
    )
    eB = Entity(
        investigation_id=test_investigation.id,
        schema="Company",
        canonical_name="B",
        aliases=[],
        properties={},
    )
    eC = Entity(
        investigation_id=test_investigation.id,
        schema="Company",
        canonical_name="C",
        aliases=[],
        properties={},
    )
    eD = Entity(
        investigation_id=test_investigation.id,
        schema="Property",
        canonical_name="D",
        aliases=[],
        properties={},
    )
    db_session.add_all([eA, eB, eC, eD])
    db_session.flush()

    r1 = Relationship(
        investigation_id=test_investigation.id,
        subject_id=eA.id,
        predicate="directorOf",
        object_id=eB.id,
        confidence=0.9,
        evidence_ids=["ev1"],
        valid_from=datetime(2020, 1, 1, tzinfo=timezone.utc),
    )
    r2 = Relationship(
        investigation_id=test_investigation.id,
        subject_id=eB.id,
        predicate="subsidiaryOf",
        object_id=eC.id,
        confidence=0.8,
        evidence_ids=["ev2"],
        valid_from=datetime(2021, 1, 1, tzinfo=timezone.utc),
    )
    r3 = Relationship(
        investigation_id=test_investigation.id,
        subject_id=eC.id,
        predicate="purchased",
        object_id=eD.id,
        confidence=0.95,
        evidence_ids=[],  # No evidence
        valid_from=datetime(2022, 1, 1, tzinfo=timezone.utc),
    )
    db_session.add_all([r1, r2, r3])
    db_session.commit()

    # 1. Full graph
    graph = get_investigation_graph(db_session, test_investigation.id)
    assert len(graph["nodes"]) == 4
    assert len(graph["edges"]) == 3

    # 2. Filter evidence-backed only
    graph_ev = get_investigation_graph(db_session, test_investigation.id, evidence_only=True)
    assert len(graph_ev["edges"]) == 2  # r3 excluded

    # 3. Filter min confidence
    graph_conf = get_investigation_graph(db_session, test_investigation.id, min_confidence=0.85)
    assert len(graph_conf["edges"]) == 2  # r2 excluded

    # 4. Hop expansion from eA (max 1 hop)
    graph_1hop = get_investigation_graph(
        db_session, test_investigation.id, root_entity_id=eA.id, max_hops=1
    )
    assert len(graph_1hop["nodes"]) == 2
    assert {n["id"] for n in graph_1hop["nodes"]} == {str(eA.id), str(eB.id)}

    # 5. Hop expansion from eA (max 2 hops)
    graph_2hop = get_investigation_graph(
        db_session, test_investigation.id, root_entity_id=eA.id, max_hops=2
    )
    assert len(graph_2hop["nodes"]) == 3
    assert {n["id"] for n in graph_2hop["nodes"]} == {str(eA.id), str(eB.id), str(eC.id)}


def test_shortest_path(db_session, test_investigation):
    # A -> B -> C and A -> D -> C (shorter or direct)
    eA = Entity(
        investigation_id=test_investigation.id,
        schema="Person",
        canonical_name="A",
        aliases=[],
        properties={},
    )
    eB = Entity(
        investigation_id=test_investigation.id,
        schema="Company",
        canonical_name="B",
        aliases=[],
        properties={},
    )
    eC = Entity(
        investigation_id=test_investigation.id,
        schema="Company",
        canonical_name="C",
        aliases=[],
        properties={},
    )
    db_session.add_all([eA, eB, eC])
    db_session.flush()

    r1 = Relationship(
        investigation_id=test_investigation.id, subject_id=eA.id, predicate="to", object_id=eB.id
    )
    r2 = Relationship(
        investigation_id=test_investigation.id, subject_id=eB.id, predicate="to", object_id=eC.id
    )
    db_session.add_all([r1, r2])
    db_session.commit()

    path = find_shortest_path(db_session, test_investigation.id, source_id=eA.id, target_id=eC.id)
    assert path is not None
    assert path["distance"] == 2
    assert [n["id"] for n in path["nodes"]] == [str(eA.id), str(eB.id), str(eC.id)]


def test_investigation_timeline(db_session, test_investigation):
    eA = Entity(
        investigation_id=test_investigation.id,
        schema="Person",
        canonical_name="Person A",
        aliases=[],
        properties={},
    )
    db_session.add(eA)
    db_session.flush()

    ev1 = Event(
        investigation_id=test_investigation.id,
        event_type="PURCHASE",
        timestamp=datetime(2021, 6, 1, 10, 0, tzinfo=timezone.utc),
        entity_ids=[str(eA.id)],
        description="Property purchased",
    )
    ev2 = Event(
        investigation_id=test_investigation.id,
        event_type="INCORPORATION",
        timestamp=datetime(2019, 1, 1, 9, 0, tzinfo=timezone.utc),
        entity_ids=[str(eA.id)],
        description="Company incorporated",
    )
    db_session.add_all([ev1, ev2])
    db_session.commit()

    timeline = get_investigation_timeline(db_session, test_investigation.id)
    assert len(timeline) >= 2
    # Verify chronological sorting
    assert timeline[0]["event_type"] == "INCORPORATION"
    assert timeline[1]["event_type"] == "PURCHASE"


def test_graph_and_timeline_api_endpoints(client, db_session, test_investigation):
    e1 = Entity(
        investigation_id=test_investigation.id,
        schema="Person",
        canonical_name="Target 1",
        aliases=[],
        properties={},
    )
    e2 = Entity(
        investigation_id=test_investigation.id,
        schema="Company",
        canonical_name="Corp 1",
        aliases=[],
        properties={},
    )
    db_session.add_all([e1, e2])
    db_session.flush()

    r = Relationship(
        investigation_id=test_investigation.id,
        subject_id=e1.id,
        predicate="owns",
        object_id=e2.id,
        confidence=0.99,
        evidence_ids=["ev_xyz"],
    )
    db_session.add(r)
    db_session.commit()

    # GET /graph
    res = client.get(f"/api/investigations/{test_investigation.id}/graph")
    assert res.status_code == 200
    data = res.json()
    assert len(data["nodes"]) == 2
    assert len(data["edges"]) == 1

    # GET /graph/path
    res_path = client.get(
        f"/api/investigations/{test_investigation.id}/graph/path?source_id={e1.id}&target_id={e2.id}"
    )
    assert res_path.status_code == 200
    path = res_path.json()
    assert path["distance"] == 1

    # GET /timeline
    res_tl = client.get(f"/api/investigations/{test_investigation.id}/timeline")
    assert res_tl.status_code == 200
    assert isinstance(res_tl.json(), list)
