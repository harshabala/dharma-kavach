from __future__ import annotations

import collections
import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.claim import Claim
from app.models.entity import Entity
from app.models.relationship import Relationship


def _parse_amount(val_str: str | None, unit: str | None = None) -> int:
    """Parses amount with currency denomination multipliers (Crore, Lakh, INR)."""
    if not val_str:
        return 0
    val_clean = str(val_str).replace(",", "").strip()
    multiplier = 1
    unit_str = (unit or "").lower()
    if "crore" in unit_str or "cr" in unit_str:
        multiplier = 10_000_000
    elif "lakh" in unit_str or "lac" in unit_str:
        multiplier = 100_000

    try:
        num_part = "".join(ch for ch in val_clean if ch.isdigit() or ch in ".-")
        if num_part:
            return int(float(num_part) * multiplier)
    except (ValueError, OverflowError):
        pass
    return 0


def calculate_financial_reconciliation(
    db: Session,
    investigation_id: uuid.UUID,
    entity_id: uuid.UUID,
) -> dict[str, Any]:
    """Computes Net Worth, scenario reconstruction, and UNRECONCILED_RESIDUAL for an entity."""
    entity = db.get(Entity, entity_id)
    if not entity or entity.investigation_id != investigation_id:
        raise ValueError("Entity not found in investigation")

    claims = list(
        db.scalars(
            select(Claim).where(
                Claim.investigation_id == investigation_id,
                Claim.subject_entity_id == entity_id,
            )
        ).all()
    )

    total_assets = 0
    total_liabilities = 0
    documented_income = 0
    documented_borrowing = 0
    documented_expenditure = 0
    asset_sales = 0
    evidence_ids: set[str] = set()

    for c in claims:
        amt = _parse_amount(c.value, c.unit)
        pred = (c.predicate or "").lower()
        if c.evidence_id:
            evidence_ids.add(str(c.evidence_id))

        if pred in ["asset", "owns", "purchased", "property", "valuation"]:
            total_assets += amt
        elif pred in ["liability", "loan", "borrowing", "debt"]:
            total_liabilities += amt
            documented_borrowing += amt
        elif pred in ["income", "salary", "dividend", "revenue"]:
            documented_income += amt
        elif pred in ["expense", "expenditure", "cost"]:
            documented_expenditure += amt
        elif pred in ["asset_sale", "sold"]:
            asset_sales += amt

    net_worth = total_assets - total_liabilities
    opening_wealth = 0
    expected_wealth = (
        opening_wealth
        + documented_income
        + documented_borrowing
        + asset_sales
        - documented_expenditure
    )
    unreconciled_residual = max(0, total_assets - expected_wealth)
    status = "UNRECONCILED_RESIDUAL" if unreconciled_residual > 0 else "RECONCILED"

    return {
        "entity_id": str(entity.id),
        "entity_name": entity.canonical_name,
        "total_assets": total_assets,
        "total_liabilities": total_liabilities,
        "net_worth": net_worth,
        "documented_income": documented_income,
        "documented_borrowing": documented_borrowing,
        "documented_expenditure": documented_expenditure,
        "expected_wealth": expected_wealth,
        "unreconciled_residual": unreconciled_residual,
        "status": status,
        "evidence_references": sorted(list(evidence_ids)),
    }


FINANCIAL_PREDICATES = {
    "transferred",
    "paid",
    "loaned",
    "funded",
    "invested",
    "purchased",
    "received",
    "remitted",
    "settled",
}


def get_money_flows(
    db: Session,
    investigation_id: uuid.UUID,
    threshold: int | None = None,
) -> dict[str, Any]:
    """Analyzes financial transactions and money movements, identifying circular counterparty flows."""
    rels = list(
        db.scalars(
            select(Relationship).where(Relationship.investigation_id == investigation_id)
        ).all()
    )

    flows = []
    adj: dict[uuid.UUID, list[uuid.UUID]] = collections.defaultdict(list)

    for r in rels:
        pred_norm = (r.predicate or "").lower().strip()
        # Only treat financial movements as money flows
        if pred_norm not in FINANCIAL_PREDICATES:
            continue

        flows.append(
            {
                "id": str(r.id),
                "from_entity_id": str(r.subject_id),
                "predicate": r.predicate,
                "to_entity_id": str(r.object_id),
                "evidence_ids": r.evidence_ids,
            }
        )
        adj[r.subject_id].append(r.object_id)

    # Detect cycles (circular flows) using DFS
    circular_flows: list[list[str]] = []
    visited: set[uuid.UUID] = set()
    rec_stack: set[uuid.UUID] = set()
    path: list[uuid.UUID] = []

    def dfs(u: uuid.UUID) -> None:
        visited.add(u)
        rec_stack.add(u)
        path.append(u)

        for v in adj.get(u, []):
            if v not in visited:
                dfs(v)
            elif v in rec_stack:
                # Cycle found from v to end of path
                idx = path.index(v)
                cycle = [str(node) for node in path[idx:]] + [str(v)]
                if cycle not in circular_flows:
                    circular_flows.append(cycle)

        path.pop()
        rec_stack.remove(u)

    for node in list(adj.keys()):
        if node not in visited:
            dfs(node)

    return {"flows": flows, "circular_flows": circular_flows}
