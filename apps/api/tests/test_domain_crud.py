from datetime import datetime, timezone


def _case(client):
    return client.post(
        "/api/investigations",
        json={"name": "Arun Kumar — synthetic", "target_entities": ["Arun Kumar"]},
    ).json()


def test_create_person_and_company(client):
    case = _case(client)
    person = client.post(
        f"/api/investigations/{case['id']}/entities",
        json={"schema": "Person", "canonical_name": "Arun Kumar", "aliases": ["A. Kumar"]},
    )
    assert person.status_code == 201
    body = person.json()
    assert body["schema"] == "Person"
    assert body["canonical_name"] == "Arun Kumar"

    company = client.post(
        f"/api/investigations/{case['id']}/entities",
        json={"schema": "Company", "canonical_name": "AK Holdings"},
    )
    assert company.status_code == 201
    listed = client.get(f"/api/investigations/{case['id']}/entities")
    assert listed.status_code == 200
    assert {row["canonical_name"] for row in listed.json()} == {"Arun Kumar", "AK Holdings"}


def test_entity_rejects_blank_name(client):
    case = _case(client)
    response = client.post(
        f"/api/investigations/{case['id']}/entities",
        json={"schema": "Person", "canonical_name": "  "},
    )
    assert response.status_code == 422


def test_source_document_evidence_claim_chain(client):
    case = _case(client)
    source = client.post(
        f"/api/investigations/{case['id']}/sources",
        json={
            "url": "https://example.test/affidavit",
            "publisher": "Example Gazette",
            "source_type": "AFFIDAVIT",
            "primary_source": True,
        },
    )
    assert source.status_code == 201
    document = client.post(
        f"/api/investigations/{case['id']}/documents",
        json={
            "source_id": source.json()["id"],
            "title": "Election affidavit",
            "document_type": "AFFIDAVIT",
            "mime_type": "text/plain",
            "content_hash": "a" * 64,
            "storage_uri": "file://objects/affidavit.txt",
        },
    )
    assert document.status_code == 201
    evidence = client.post(
        f"/api/investigations/{case['id']}/evidence",
        json={
            "document_id": document.json()["id"],
            "quoted_span": "Arun Kumar is a director of AK Holdings.",
            "page": 1,
            "paragraph": 3,
        },
    )
    assert evidence.status_code == 201
    person = client.post(
        f"/api/investigations/{case['id']}/entities",
        json={"schema": "Person", "canonical_name": "Arun Kumar"},
    ).json()
    company = client.post(
        f"/api/investigations/{case['id']}/entities",
        json={"schema": "Company", "canonical_name": "AK Holdings"},
    ).json()
    claim = client.post(
        f"/api/investigations/{case['id']}/claims",
        json={
            "subject_entity_id": person["id"],
            "predicate": "directorOf",
            "object_entity_id": company["id"],
            "claim_status": "REPORTED",
            "source_id": source.json()["id"],
            "evidence_id": evidence.json()["id"],
        },
    )
    assert claim.status_code == 201
    fetched = client.get(f"/api/investigations/{case['id']}")
    assert fetched.json()["evidence_count"] == 1
    assert fetched.json()["claim_count"] == 1
    assert fetched.json()["entity_count"] == 2


def test_evidence_requires_quoted_span(client):
    case = _case(client)
    document = client.post(
        f"/api/investigations/{case['id']}/documents",
        json={
            "title": "clip",
            "content_hash": "b" * 64,
            "storage_uri": "file://objects/clip.txt",
        },
    ).json()
    response = client.post(
        f"/api/investigations/{case['id']}/evidence",
        json={"document_id": document["id"], "quoted_span": "   "},
    )
    assert response.status_code == 422


def test_reported_claim_without_evidence_rejected(client):
    case = _case(client)
    response = client.post(
        f"/api/investigations/{case['id']}/claims",
        json={"predicate": "owns", "claim_status": "REPORTED"},
    )
    assert response.status_code == 422
    assert "evidence" in response.json()["detail"].lower()


def test_claim_with_missing_evidence_rejected(client):
    case = _case(client)
    missing = "00000000-0000-0000-0000-000000000099"
    response = client.post(
        f"/api/investigations/{case['id']}/claims",
        json={
            "predicate": "owns",
            "claim_status": "REPORTED",
            "evidence_id": missing,
        },
    )
    assert response.status_code == 422


def test_unknown_claim_may_lack_evidence(client):
    case = _case(client)
    response = client.post(
        f"/api/investigations/{case['id']}/claims",
        json={"predicate": "netWorth", "claim_status": "UNKNOWN"},
    )
    assert response.status_code == 201


def test_relationship_requires_both_ends_and_valid_range(client):
    case = _case(client)
    person = client.post(
        f"/api/investigations/{case['id']}/entities",
        json={"schema": "Person", "canonical_name": "Arun Kumar"},
    ).json()
    asset = client.post(
        f"/api/investigations/{case['id']}/entities",
        json={"schema": "Property", "canonical_name": "Property X"},
    ).json()
    missing_object = client.post(
        f"/api/investigations/{case['id']}/relationships",
        json={"subject_id": person["id"], "predicate": "owns"},
    )
    assert missing_object.status_code == 422

    inverted = client.post(
        f"/api/investigations/{case['id']}/relationships",
        json={
            "subject_id": person["id"],
            "predicate": "owns",
            "object_id": asset["id"],
            "valid_from": "2024-01-01T00:00:00Z",
            "valid_to": "2020-01-01T00:00:00Z",
        },
    )
    assert inverted.status_code == 422

    ok = client.post(
        f"/api/investigations/{case['id']}/relationships",
        json={
            "subject_id": person["id"],
            "predicate": "owns",
            "object_id": asset["id"],
            "valid_from": "2020-01-01T00:00:00Z",
            "observed_at": datetime.now(timezone.utc).isoformat(),
            "status": "REPORTED",
        },
    )
    assert ok.status_code == 201
    hops = client.get(f"/api/entities/{person['id']}/relationships")
    assert hops.status_code == 200
    assert hops.json()[0]["predicate"] == "owns"


def test_event_amount_requires_currency(client):
    case = _case(client)
    response = client.post(
        f"/api/investigations/{case['id']}/events",
        json={"event_type": "TRANSFER", "amount": "50000000"},
    )
    assert response.status_code == 422
    ok = client.post(
        f"/api/investigations/{case['id']}/events",
        json={
            "event_type": "TRANSFER",
            "amount": "50000000",
            "currency": "INR",
            "description": "₹5 crore",
        },
    )
    assert ok.status_code == 201
    assert ok.json()["amount"] == "50000000.0000" or ok.json()["amount"].startswith("50000000")


def test_hypothesis_crud(client):
    case = _case(client)
    created = client.post(
        f"/api/investigations/{case['id']}/hypotheses",
        json={"statement": "Arun Kumar owns Property X", "type": "OWNERSHIP"},
    )
    assert created.status_code == 201
    assert created.json()["status"] == "UNTESTED"
    listed = client.get(f"/api/investigations/{case['id']}/hypotheses")
    assert len(listed.json()) == 1


def test_cannot_attach_source_from_another_investigation(client):
    first = _case(client)
    second = _case(client)
    source = client.post(
        f"/api/investigations/{first['id']}/sources",
        json={"url": "https://example.test/a"},
    ).json()
    response = client.post(
        f"/api/investigations/{second['id']}/documents",
        json={
            "source_id": source["id"],
            "title": "stolen",
            "content_hash": "c" * 64,
            "storage_uri": "file://objects/stolen.txt",
        },
    )
    assert response.status_code == 422


def test_nested_routes_404_missing_investigation(client):
    missing = "00000000-0000-0000-0000-000000000001"
    response = client.get(f"/api/investigations/{missing}/entities")
    assert response.status_code == 404


def test_scoped_entity_identifiers(client):
    case1 = _case(client)
    case2 = _case(client)
    ident = {"scheme": "PAN", "value": "ABCDE1234F", "jurisdiction": "IN"}
    e1 = client.post(
        f"/api/investigations/{case1['id']}/entities",
        json={"schema": "Person", "canonical_name": "Person One", "identifiers": [ident]},
    )
    assert e1.status_code == 201

    # Second entity in different case with same identifier succeeds
    e2 = client.post(
        f"/api/investigations/{case2['id']}/entities",
        json={"schema": "Person", "canonical_name": "Person Two", "identifiers": [ident]},
    )
    assert e2.status_code == 201
