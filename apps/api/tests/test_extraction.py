from tests.fixtures_golden import GOLDEN_DOCUMENTS


def _seed(client):
    case = client.post(
        "/api/investigations",
        json={"name": "Arun Kumar golden fixture"},
    ).json()
    for name, text in GOLDEN_DOCUMENTS:
        response = client.post(
            f"/api/investigations/{case['id']}/ingest/file",
            files={"file": (name, text.encode(), "text/plain")},
        )
        assert response.status_code in {200, 201}
    return case


def test_golden_extract_creates_entities_claims_and_spans(client):
    case = _seed(client)
    response = client.post(f"/api/investigations/{case['id']}/extract")
    assert response.status_code == 200
    summary = response.json()
    assert summary["document_count"] == 5
    assert summary["entity_count"] >= 3
    assert summary["claim_count"] >= 6
    assert summary["evidence_count"] >= 6

    entities = client.get(f"/api/investigations/{case['id']}/entities").json()
    names = {row["canonical_name"] for row in entities}
    assert {"Arun Kumar", "AK Holdings", "Property X"} <= names
    schemas = {row["canonical_name"]: row["schema"] for row in entities}
    assert schemas["Arun Kumar"] == "Person"
    assert schemas["AK Holdings"] == "Company"
    assert schemas["Property X"] == "Property"

    claims = client.get(f"/api/investigations/{case['id']}/claims").json()
    assert all(row["evidence_id"] for row in claims)
    predicates = {row["predicate"] for row in claims}
    assert {"directorOf", "owns"} <= predicates
    values = {row["value"] for row in claims if row["value"]}
    assert "40000000" in values
    assert "120000000" in values
    assert "50000000" in values

    rels = client.get(f"/api/investigations/{case['id']}/relationships").json()
    rel_preds = {row["predicate"] for row in rels}
    assert {"directorOf", "owns"} <= rel_preds
    assert all(row["subject_id"] and row["object_id"] for row in rels)


def test_extract_is_idempotent(client):
    case = _seed(client)
    first = client.post(f"/api/investigations/{case['id']}/extract").json()
    second = client.post(f"/api/investigations/{case['id']}/extract").json()
    assert first["claim_count"] == second["claim_count"]
    claims = client.get(f"/api/investigations/{case['id']}/claims").json()
    assert len(claims) == first["claim_count"]


def test_extract_rejects_empty_investigation(client):
    case = client.post("/api/investigations", json={"name": "empty"}).json()
    response = client.post(f"/api/investigations/{case['id']}/extract")
    assert response.status_code == 200
    assert response.json()["claim_count"] == 0


def test_purchased_stays_purchased_not_owns(client):
    case = _seed(client)
    client.post(f"/api/investigations/{case['id']}/extract")
    rels = client.get(f"/api/investigations/{case['id']}/relationships").json()
    assert {row["predicate"] for row in rels} >= {"directorOf", "owns", "purchased"}


def test_newspaper_claim_is_reported_not_observed(client):
    case = _seed(client)
    client.post(f"/api/investigations/{case['id']}/extract")
    claims = client.get(f"/api/investigations/{case['id']}/claims").json()
    worth = [row for row in claims if row["value"] == "120000000"]
    assert worth
    assert worth[0]["claim_status"] == "REPORTED"
