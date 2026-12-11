from dataclasses import dataclass, asdict
from typing import Any, Dict, List


@dataclass
class ClaimTrackingRecord:
    """
    Phase 2: Full-lineage claim tracking record.
    Preserves the original generated answer and every extracted claim alongside
    its evidence, score, classification, filtered claims, and final delivered answer.
    """

    original_answer: str
    extracted_claims: List[str]
    claim_records: List[Dict[str, Any]]
    filtered_claims: List[Dict[str, Any]]
    retained_claims: List[Dict[str, Any]]
    final_delivered_answer: str
    abstained: bool
    raw_total_claims: int
    raw_supported: int
    raw_partially_supported: int
    raw_unsupported: int
    raw_contradicted: int
    raw_hallucination_rate: float
    final_hallucination_rate: float
    unsupported_claim_rate: float
    contradiction_rate: float
    answer_completeness: float

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class ClaimTracker:
    """Builds immutable Phase 2 ClaimTrackingRecord objects without discarding raw claims."""

    @staticmethod
    def build_record(
        original_answer: str,
        verified_claims: List[Dict[str, Any]],
        filtered_claims: List[Dict[str, Any]],
        retained_claims: List[Dict[str, Any]],
        final_delivered_answer: str,
        abstained: bool,
    ) -> ClaimTrackingRecord:
        raw_total = len(verified_claims)
        raw_sup = sum(1 for c in verified_claims if c["status"] == "SUPPORTED")
        raw_part = sum(1 for c in verified_claims if c["status"] == "PARTIALLY_SUPPORTED")
        raw_unsup = sum(1 for c in verified_claims if c["status"] == "UNSUPPORTED")
        raw_contra = sum(1 for c in verified_claims if c["status"] == "CONTRADICTED")

        raw_hal = round(((raw_unsup + raw_contra) / raw_total) * 100.0, 2) if raw_total > 0 else 0.0
        unsup_rate = round((raw_unsup / raw_total) * 100.0, 2) if raw_total > 0 else 0.0
        contra_rate = round((raw_contra / raw_total) * 100.0, 2) if raw_total > 0 else 0.0

        if abstained or not retained_claims:
            final_hal = 0.0
            completeness = 0.0
        else:
            fin_tot = len(retained_claims)
            fin_bad = sum(1 for c in retained_claims if c["status"] in ("UNSUPPORTED", "CONTRADICTED"))
            final_hal = round((fin_bad / fin_tot) * 100.0, 2)
            completeness = round((len(retained_claims) / raw_total) * 100.0, 2) if raw_total > 0 else 0.0

        return ClaimTrackingRecord(
            original_answer=original_answer,
            extracted_claims=[c["claim"] for c in verified_claims],
            claim_records=verified_claims,
            filtered_claims=filtered_claims,
            retained_claims=retained_claims,
            final_delivered_answer=final_delivered_answer,
            abstained=abstained,
            raw_total_claims=raw_total,
            raw_supported=raw_sup,
            raw_partially_supported=raw_part,
            raw_unsupported=raw_unsup,
            raw_contradicted=raw_contra,
            raw_hallucination_rate=raw_hal,
            final_hallucination_rate=final_hal,
            unsupported_claim_rate=unsup_rate,
            contradiction_rate=contra_rate,
            answer_completeness=completeness,
        )
