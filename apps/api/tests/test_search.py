def _case(client, name="Search Case"):
    return client.post("/api/investigations", json={"name": name}).json()


def test_search_empty_query(client):
    case = _case(client)
    res = client.get(f"/api/investigations/{case['id']}/search?q=%20")
    # FastAPI Query(min_length=1) will reject empty or whitespace if stripped, or service returns empty
    assert res.status_code in {200, 422}
    if res.status_code == 200:
        assert res.json()["total"] == 0


def test_search_finds_entities_by_name_and_alias(client):
    case = _case(client)
    client.post(
        f"/api/investigations/{case['id']}/entities",
        json={
            "schema": "Person",
            "canonical_name": "Arun Kumar",
            "aliases": ["A. Kumar"],
        },
    )

    # Search canonical name
    res = client.get(f"/api/investigations/{case['id']}/search?q=Arun")
    assert res.status_code == 200
    body = res.json()
    assert body["total"] >= 1
    entity_results = [r for r in body["results"] if r["type"] == "entity"]
    assert len(entity_results) == 1
    assert entity_results[0]["title"] == "Arun Kumar"
    assert "canonical_name_match" in entity_results[0]["match_reasons"]

    # Search alias
    res_alias = client.get(f"/api/investigations/{case['id']}/search?q=Kumar")
    assert res_alias.status_code == 200
    body_alias = res_alias.json()
    assert any(r["title"] == "Arun Kumar" for r in body_alias["results"])


def test_search_graph_expansion_includes_connected_entities(client):
    case = _case(client)
    p = client.post(
        f"/api/investigations/{case['id']}/entities",
        json={"schema": "Person", "canonical_name": "Arun Kumar"},
    ).json()
    c = client.post(
        f"/api/investigations/{case['id']}/entities",
        json={"schema": "Company", "canonical_name": "AK Holdings"},
    ).json()

    # Link them via relationship
    client.post(
        f"/api/investigations/{case['id']}/relationships",
        json={
            "subject_id": p["id"],
            "object_id": c["id"],
            "predicate": "directorOf",
            "status": "OBSERVED",
        },
    )

    res = client.get(f"/api/investigations/{case['id']}/search?q=Arun")
    assert res.status_code == 200
    results = res.json()["results"]
    entity_result = next(r for r in results if r["entity_id"] == p["id"])
    assert len(entity_result["connected_entities"]) == 1
    connected = entity_result["connected_entities"][0]
    assert connected["canonical_name"] == "AK Holdings"
    assert connected["relationship"] == "directorOf"


def test_search_finds_claims_and_evidence_grounding(client):
    case = _case(client)
    # Ingest document
    doc = client.post(
        f"/api/investigations/{case['id']}/ingest/file",
        files={
            "file": ("affidavit.txt", b"Arun Kumar owns Property X in New Delhi.", "text/plain")
        },
    ).json()

    evidence = client.post(
        f"/api/investigations/{case['id']}/evidence",
        json={
            "document_id": doc["id"],
            "quoted_span": "Arun Kumar owns Property X",
            "page": 1,
            "paragraph": 1,
        },
    ).json()

    client.post(
        f"/api/investigations/{case['id']}/claims",
        json={
            "predicate": "owns",
            "claim_status": "OBSERVED",
            "claim_text": "Arun Kumar owns Property X in New Delhi",
            "evidence_id": evidence["id"],
        },
    )

    res = client.get(f"/api/investigations/{case['id']}/search?q=Property+X")
    assert res.status_code == 200
    body = res.json()
    assert body["total"] >= 1

    claim_results = [r for r in body["results"] if r["type"] == "claim"]
    assert len(claim_results) >= 1
    claim = claim_results[0]
    assert claim["evidence"] is not None
    assert claim["evidence"]["quoted_span"] == "Arun Kumar owns Property X"
    assert claim["evidence"]["document_title"] == "affidavit.txt"


def test_search_respects_investigation_isolation(client):
    case1 = _case(client, "Case One")
    case2 = _case(client, "Case Two")

    client.post(
        f"/api/investigations/{case1['id']}/entities",
        json={"schema": "Person", "canonical_name": "Target Alpha"},
    )
    client.post(
        f"/api/investigations/{case2['id']}/entities",
        json={"schema": "Person", "canonical_name": "Target Beta"},
    )

    res1 = client.get(f"/api/investigations/{case1['id']}/search?q=Target")
    assert res1.status_code == 200
    titles1 = [r["title"] for r in res1.json()["results"]]
    assert "Target Alpha" in titles1
    assert "Target Beta" not in titles1

    res2 = client.get(f"/api/investigations/{case2['id']}/search?q=Target")
    assert res2.status_code == 200
    titles2 = [r["title"] for r in res2.json()["results"]]
    assert "Target Beta" in titles2
    assert "Target Alpha" not in titles2


def test_search_filters_by_type_and_schema(client):
    case = _case(client)
    client.post(
        f"/api/investigations/{case['id']}/entities",
        json={"schema": "Person", "canonical_name": "Special Secret Person"},
    )
    client.post(
        f"/api/investigations/{case['id']}/entities",
        json={"schema": "Company", "canonical_name": "Special Secret Corp"},
    )

    # Filter type=entity and schema=Company
    res = client.get(f"/api/investigations/{case['id']}/search?q=Secret&type=entity&schema=Company")
    assert res.status_code == 200
    results = res.json()["results"]
    assert len(results) == 1
    assert results[0]["title"] == "Special Secret Corp"


def test_search_on_extracted_golden_fixture(client):
    from tests.fixtures_golden import GOLDEN_DOCUMENTS

    case = _case(client, "Golden Search Case")
    for name, text in GOLDEN_DOCUMENTS:
        client.post(
            f"/api/investigations/{case['id']}/ingest/file",
            files={"file": (name, text.encode("utf-8"), "text/plain")},
        )
    extract_res = client.post(f"/api/investigations/{case['id']}/extract")
    assert extract_res.status_code == 200

    # Search for Arun Kumar
    res = client.get(f"/api/investigations/{case['id']}/search?q=Arun+Kumar")
    assert res.status_code == 200
    body = res.json()
    assert body["total"] > 0

    # Verify Arun Kumar entity is top ranked and has connected AK Holdings
    arun = next(r for r in body["results"] if r["type"] == "entity" and r["title"] == "Arun Kumar")
    assert arun["score"] == 1.0
    connected_names = [c["canonical_name"] for c in arun["connected_entities"]]
    assert "AK Holdings" in connected_names

    # Search for Property X
    prop_res = client.get(f"/api/investigations/{case['id']}/search?q=Property+X")
    assert prop_res.status_code == 200
    prop_body = prop_res.json()
    assert any(r["title"] == "Property X" for r in prop_body["results"])

    # Search for registered value / crore amount
    crore_res = client.get(f"/api/investigations/{case['id']}/search?q=crore")
    assert crore_res.status_code == 200
    assert crore_res.json()["total"] > 0
