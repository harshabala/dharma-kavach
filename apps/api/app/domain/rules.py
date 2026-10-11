from datetime import datetime
from decimal import Decimal

from app.domain.enums import ClaimStatus

_MAY_LACK_EVIDENCE = {
    ClaimStatus.UNKNOWN,
    ClaimStatus.INFERENCE,
    ClaimStatus.MODEL_OBSERVATION,
}


def claim_is_grounded(claim_status: str, evidence_id: object | None) -> bool:
    """Material assertions require evidence. UNKNOWN/INFERENCE/MODEL_OBSERVATION may be ungrounded."""
    return claim_status in _MAY_LACK_EVIDENCE or evidence_id is not None


def source_lineage_independent(
    duplicate_of_id: object | None, derived_from_id: object | None
) -> bool:
    return duplicate_of_id is None and derived_from_id is None


def temporal_range_valid(valid_from: datetime | None, valid_to: datetime | None) -> bool:
    if valid_from is None or valid_to is None:
        return True
    return valid_from <= valid_to


def amount_has_currency(amount: Decimal | None, currency: str | None) -> bool:
    if amount is None:
        return True
    return bool(currency and currency.strip())
