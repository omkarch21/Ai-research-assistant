from typing import Any, Dict, List
from app.services.prompt_framework.anti_hallucination import ABSTENTION_FALLBACK_RESPONSE


class ConfidenceFilter:
    """
    Evidence-Based Confidence Filtering & Abstention Engine (Modules 5 & 6).
    Uses deterministic retrieval relevance, claim verification, and citation validity
    rather than uncalibrated LLM self-reported confidence.
    """

    HIGH_SUPPORT_THRESHOLD = 0.65
    PARTIAL_SUPPORT_THRESHOLD = 0.35
    MIN_RETRIEVAL_SCORE = 0.08

    @classmethod
    def evaluate_and_filter(
        cls,
        raw_answer: str,
        chunks: List[Dict[str, Any]],
        claim_report: Dict[str, Any],
        citation_report: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Applies evidence thresholds and abstention rules to the verified answer."""
        warnings: List[str] = list(citation_report.get("warnings", []))

        # 1. Abstain immediately if no relevant chunks were retrieved
        max_rel = max((c.get("score", 0.0) for c in chunks), default=0.0)
        if not chunks or max_rel < cls.MIN_RETRIEVAL_SCORE:
            return {
                "verification_status": "UNSUPPORTED",
                "evidence_support_score": 0.0,
                "abstention_status": True,
                "final_answer": ABSTENTION_FALLBACK_RESPONSE,
                "warnings": warnings + ["No sufficiently relevant evidence chunks were retrieved from this paper."],
            }

        contradicted = claim_report.get("contradicted_count", 0)
        unsupported = claim_report.get("unsupported_count", 0)
        supported = claim_report.get("supported_count", 0)
        partial = claim_report.get("partially_supported_count", 0)
        coverage = claim_report.get("evidence_coverage", 0.0)
        cit_rate = citation_report.get("citation_validity_rate", 0.0)

        # 2. Compute deterministic evidence-based support score (0.0 - 1.0)
        support_score = round(
            min(1.0, (0.35 * min(1.0, max_rel * 1.5)) + (0.45 * coverage) + (0.20 * cit_rate)),
            4,
        )

        # 3. Abstain on contradiction without support, or zero valid citations when claims exist, or low support
        if contradicted > 0 and supported == 0:
            return {
                "verification_status": "CONTRADICTED",
                "evidence_support_score": support_score,
                "abstention_status": True,
                "final_answer": ABSTENTION_FALLBACK_RESPONSE,
                "warnings": warnings + ["Generated claims contradicted retrieved paper evidence; answer rejected."],
            }

        if (supported + partial) == 0 or support_score < cls.PARTIAL_SUPPORT_THRESHOLD:
            return {
                "verification_status": "UNSUPPORTED",
                "evidence_support_score": support_score,
                "abstention_status": True,
                "final_answer": ABSTENTION_FALLBACK_RESPONSE,
                "warnings": warnings + ["Insufficient verified claim support in the uploaded paper."],
            }

        # 4. Partial support: retain verified/partial claims with explicit warning
        filtered_answer = claim_report.get("filtered_answer") or raw_answer
        if contradicted > 0 or unsupported > 0 or support_score < cls.HIGH_SUPPORT_THRESHOLD:
            if unsupported > 0:
                warnings.append(f"Removed {unsupported} unsupported claim(s) lacking direct paper evidence.")
            if contradicted > 0:
                warnings.append(f"Removed {contradicted} claim(s) that contradicted retrieved paper evidence.")
            return {
                "verification_status": "PARTIALLY_SUPPORTED",
                "evidence_support_score": support_score,
                "abstention_status": False,
                "final_answer": filtered_answer,
                "warnings": warnings,
            }

        # 5. High evidence support: accept verified answer
        return {
            "verification_status": "SUPPORTED",
            "evidence_support_score": support_score,
            "abstention_status": False,
            "final_answer": filtered_answer,
            "warnings": warnings,
        }


confidence_filter = ConfidenceFilter()
