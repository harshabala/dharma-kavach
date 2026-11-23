"""Score dharma-kavach against the B-SMILE answer key.

The case and its key are hand-written from public news (see README.md). This module only
reads the API's output; it never changes what the pipeline does.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

CASE_DIR = Path(__file__).parent
KEY = json.loads((CASE_DIR / "answer_key.json").read_text(encoding="utf-8"))

# Targets for workstream 2 ("extraction meets targets"). Agreed by the coordinator, 2026-11-23.
TARGETS = {
    "entity_recall": 0.80,
    "relationship_recall": 0.60,
    "amount_recall": 0.80,
    "genuine_contradictions_found": 3,  # of 4
    "false_high_severity": 0,
    "unverified_spans": 0,
}

_SUFFIX = re.compile(r"\b(pvt|private|ltd|limited|llp|inc|co)\b")


def normalize(name: str) -> str:
    text = name.lower().replace("&", " and ")
    text = re.sub(r"[^a-z0-9 ]+", " ", text)
    text = _SUFFIX.sub(" ", text)
    return " ".join(text.split())


def documents() -> dict[str, str]:
    return {
        doc_id: (CASE_DIR / "documents" / filename).read_text(encoding="utf-8")
        for doc_id, filename in KEY["documents"].items()
    }


def seed(client) -> dict:
    case = client.post("/api/investigations", json={"name": KEY["case"]}).json()
    for filename in KEY["documents"].values():
        body = (CASE_DIR / "documents" / filename).read_bytes()
        response = client.post(
            f"/api/investigations/{case['id']}/ingest/file",
            files={"file": (filename, body, "text/plain")},
        )
        assert response.status_code in {200, 201}, response.text
    return case


def _overlaps(found: str | None, expected: str) -> bool:
    if not found:
        return False
    a, b = normalize(found), normalize(expected)
    return bool(a) and bool(b) and (a in b or b in a)


def score(client, prepare=None) -> dict:
    """Run extraction on the seeded case and compare with the key. Returns a report dict.

    `prepare(client, case_id)` runs after ingest and before extraction; tests use it to check
    that the scorer counts what it is given.
    """
    case = seed(client)
    case_id = case["id"]
    if prepare:
        prepare(client, case_id)
    summary = client.post(f"/api/investigations/{case_id}/extract").json()
    entities = client.get(f"/api/investigations/{case_id}/entities").json()
    claims = client.get(f"/api/investigations/{case_id}/claims").json()
    relationships = client.get(f"/api/investigations/{case_id}/relationships").json()
    evidence = client.get(f"/api/investigations/{case_id}/evidence").json()
    contradictions = client.get(f"/api/investigations/{case_id}/contradictions").json()
    if isinstance(contradictions, dict):
        contradictions = contradictions.get("contradictions", contradictions.get("items", []))

    # Entities: matched when any extracted name or alias equals a key name or alias.
    found_names: dict[str, dict] = {}
    for row in entities:
        for name in [row["canonical_name"], *row.get("aliases", [])]:
            found_names[normalize(str(name))] = row
    entity_hits, entity_type_hits, entity_by_key = [], 0, {}
    for item in KEY["entities"]:
        names = {normalize(n) for n in [item["name"], *item["aliases"]]}
        match = next((found_names[n] for n in names if n in found_names), None)
        if match:
            entity_hits.append(item["id"])
            entity_by_key[item["id"]] = match["id"]
            if str(match.get("schema", "")).lower() == item["type"].lower():
                entity_type_hits += 1

    # Relationships: matched on subject and object (the predicate vocabulary is the tool's own).
    pairs = {(r["subject_id"], r["object_id"]) for r in relationships}
    rel_hits = [
        f"{r['subject']}->{r['object']}"
        for r in KEY["relationships"]
        if (entity_by_key.get(r["subject"]), entity_by_key.get(r["object"])) in pairs
    ]

    # Amounts: matched when any claim carries the exact rupee value.
    values = {str(c["value"]) for c in claims if c.get("value")}
    amount_hits = [a["label"] for a in KEY["amounts"] if str(a["value_inr"]) in values]

    # Contradictions: a genuine one is found when a reported conflict cites both key passages.
    def cites(result: dict, side: dict) -> bool:
        quotes = [
            (result.get("claim_a") or {}).get("evidence_quote"),
            (result.get("claim_b") or {}).get("evidence_quote"),
        ]
        return any(_overlaps(q, side["quote"]) for q in quotes)

    genuine = [c for c in KEY["contradictions"] if c["genuine"]]
    benign = [c for c in KEY["contradictions"] if not c["genuine"]]
    found_genuine = [
        c["id"]
        for c in genuine
        if any(cites(r, c["a"]) and cites(r, c["b"]) for r in contradictions)
    ]
    false_high = [
        c["id"]
        for c in benign
        for r in contradictions
        if str(r.get("severity", "")).upper() == "HIGH" and cites(r, c["a"]) and cites(r, c["b"])
    ]

    # Guard rail: every stored quote must be an exact slice of an ingested document.
    corpus = list(documents().values())
    unverified = [
        e.get("quoted_span")
        for e in evidence
        if e.get("quoted_span") and not any(e["quoted_span"] in text for text in corpus)
    ]

    n_ent, n_rel, n_amt = len(KEY["entities"]), len(KEY["relationships"]), len(KEY["amounts"])
    return {
        "summary": summary,
        "entity_recall": len(entity_hits) / n_ent,
        "entity_type_accuracy": (entity_type_hits / len(entity_hits)) if entity_hits else 0.0,
        "entities_found": entity_hits,
        "entities_extracted": len(entities),
        "relationship_recall": len(rel_hits) / n_rel,
        "relationships_found": rel_hits,
        "amount_recall": len(amount_hits) / n_amt,
        "amounts_found": amount_hits,
        "genuine_contradictions_found": len(found_genuine),
        "genuine_contradictions_total": len(genuine),
        "contradictions_found": found_genuine,
        "contradictions_reported": len(contradictions),
        "false_high_severity": len(false_high),
        "unverified_spans": len(unverified),
    }


def meets_targets(report: dict) -> dict[str, bool]:
    return {
        "entity_recall": report["entity_recall"] >= TARGETS["entity_recall"],
        "relationship_recall": report["relationship_recall"] >= TARGETS["relationship_recall"],
        "amount_recall": report["amount_recall"] >= TARGETS["amount_recall"],
        "genuine_contradictions_found": report["genuine_contradictions_found"]
        >= TARGETS["genuine_contradictions_found"],
        "false_high_severity": report["false_high_severity"] <= TARGETS["false_high_severity"],
        "unverified_spans": report["unverified_spans"] <= TARGETS["unverified_spans"],
    }
