def test_list_investigations_empty(client):
    response = client.get("/api/investigations")
    assert response.status_code == 200
    assert response.json() == []


def test_create_and_get_investigation(client):
    created = client.post(
        "/api/investigations",
        json={
            "name": "Arun Kumar — synthetic",
            "description": "Golden fixture workspace",
            "target_entities": ["Arun Kumar"],
            "research_questions": ["Who owns Property X?"],
        },
    )
    assert created.status_code == 201
    body = created.json()
    assert body["name"] == "Arun Kumar — synthetic"
    assert body["status"] == "DRAFT"
    assert body["evidence_count"] == 0
    assert body["entity_count"] == 0
    assert body["claim_count"] == 0

    fetched = client.get(f"/api/investigations/{body['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["id"] == body["id"]


def test_create_rejects_empty_name(client):
    response = client.post("/api/investigations", json={"name": "  "})
    assert response.status_code == 422


def test_missing_investigation_404(client):
    response = client.get("/api/investigations/00000000-0000-0000-0000-000000000001")
    assert response.status_code == 404


def test_update_status(client):
    created = client.post("/api/investigations", json={"name": "Case A"}).json()
    patched = client.patch(
        f"/api/investigations/{created['id']}",
        json={"status": "ACTIVE"},
    )
    assert patched.status_code == 200
    assert patched.json()["status"] == "ACTIVE"
