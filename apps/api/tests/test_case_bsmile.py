"""The B-SMILE case: a real public-document test with a hand-written answer key.

Plan workstream 1 ("a real test case") is done when the key exists and the current build is
scored against it. Workstream 2 is done when `test_bsmile_meets_targets` passes; until then it is
a strict xfail, so a build that starts passing is reported (XPASS) and the marker must be removed.
"""

import json

import pytest

from tests.cases.bsmile.scoring import KEY, documents, meets_targets, normalize, score


def test_answer_key_quotes_are_exact_slices():
    docs = documents()
    items = [*KEY["entities"], *KEY["relationships"], *KEY["amounts"]]
    for item in items:
        assert item["quote"] in docs[item["doc"]], item
    for conflict in KEY["contradictions"]:
        for side in ("a", "b"):
            assert conflict[side]["quote"] in docs[conflict[side]["doc"]], conflict["id"]


def test_answer_key_references_resolve():
    ids = {e["id"] for e in KEY["entities"]}
    for rel in KEY["relationships"]:
        assert rel["subject"] in ids and rel["object"] in ids, rel
    for amount in KEY["amounts"]:
        assert amount["subject"] in ids, amount
    assert sum(1 for c in KEY["contradictions"] if c["genuine"]) == 4


def test_normalize_ignores_company_suffixes():
    assert normalize("Infra Support Engineering Consultants Pvt Ltd") == normalize(
        "Infra Support Engineering Consultants"
    )
    assert normalize("T&T Infra Ltd") == "t and t infra"


def test_scorer_counts_entities_it_is_given(client):
    """A zero score must mean the extractor found nothing, not that the scorer is broken."""

    def add_two(client, case_id):
        for name, schema in (("MVR Infra Projects Ltd", "Company"), ("Maheshwar Rao", "Person")):
            response = client.post(
                f"/api/investigations/{case_id}/entities",
                json={"schema": schema, "canonical_name": name, "aliases": [], "properties": {}},
            )
            assert response.status_code == 201, response.text

    report = score(client, prepare=add_two)
    assert set(report["entities_found"]) == {"mvr", "rao"}
    assert report["entity_type_accuracy"] == 1.0


def test_bsmile_case_is_scored_and_spans_verified(client):
    report = score(client)
    print("\nB-SMILE case score:\n" + json.dumps(report, indent=2, default=str))
    assert report["summary"]["document_count"] == len(KEY["documents"])
    # Guard rail that must hold today and always: no stored quote outside the documents.
    assert report["unverified_spans"] == 0


@pytest.mark.xfail(
    strict=True, reason="Workstream 2: extraction does not yet meet the B-SMILE targets"
)
def test_bsmile_meets_targets(client):
    report = score(client)
    assert all(meets_targets(report).values()), meets_targets(report)
