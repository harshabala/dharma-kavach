from datetime import datetime, timezone
from decimal import Decimal

from app.domain.enums import ClaimStatus
from app.domain.rules import (
    amount_has_currency,
    claim_is_grounded,
    source_lineage_independent,
    temporal_range_valid,
)
from app.services.graph_extract import claim_status_for_text


def test_reported_claim_requires_evidence():
    assert claim_is_grounded(ClaimStatus.REPORTED, evidence_id=None) is False
    assert claim_is_grounded(ClaimStatus.REPORTED, evidence_id="e1") is True


def test_unknown_and_inference_may_lack_evidence():
    assert claim_is_grounded(ClaimStatus.UNKNOWN, None) is True
    assert claim_is_grounded(ClaimStatus.INFERENCE, None) is True
    assert claim_is_grounded(ClaimStatus.MODEL_OBSERVATION, None) is True


def test_court_finding_requires_evidence():
    assert claim_is_grounded(ClaimStatus.COURT_FINDING, None) is False


def test_independent_source_has_no_parent():
    assert source_lineage_independent(None, None) is True
    assert source_lineage_independent("src-a", None) is False


def test_temporal_range_rejects_inverted_dates():
    start = datetime(2024, 1, 1, tzinfo=timezone.utc)
    end = datetime(2020, 1, 1, tzinfo=timezone.utc)
    assert temporal_range_valid(start, end) is False
    assert temporal_range_valid(end, start) is True
    assert temporal_range_valid(start, None) is True


def test_alleged_is_not_collapsed_to_reported():
    assert claim_status_for_text("It was alleged that Arun Kumar owns Property X.") == "ALLEGED"
    assert (
        claim_status_for_text("Indian Express reported that Property X is worth ₹12 crore.")
        == "REPORTED"
    )


def test_amount_requires_currency():
    assert amount_has_currency(Decimal("50000000"), None) is False
    assert amount_has_currency(Decimal("50000000"), "INR") is True
    assert amount_has_currency(None, None) is True
