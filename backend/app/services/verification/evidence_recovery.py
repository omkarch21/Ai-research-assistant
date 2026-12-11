from typing import Any, Dict, List
from app.services.chat_engine.vector_store import DocumentChunk, PaperVectorStore
from app.services.verification.claim_verifier import ClaimVerifier


class EvidenceRecoveryEngine:
    """
    Phase 11.5: Evidence-Based Claim Recovery.
    When a claim is PARTIALLY_SUPPORTED or UNSUPPORTED against initial context,
    searches the full paper chunks for additional evidence, regenerates/re-grounds
    the claim strictly from that evidence, re-verifies it, and tracks all attempts.
    """

    @staticmethod
    def attempt_recovery(
        rejected_claims: List[Dict[str, Any]],
        full_paper_chunks: List[DocumentChunk],
        paper_id: int,
        min_retrieval_score: float = 0.08,
    ) -> Dict[str, Any]:
        recovered: List[Dict[str, Any]] = []
        unrecoverable: List[Dict[str, Any]] = []
        recovery_log: List[Dict[str, Any]] = []

        for item in rejected_claims:
            claim_text = item.get("claim", "")
            orig_status = item.get("status", "UNSUPPORTED")

            # Do not recover contradicted claims without explicit resolution
            if orig_status == "CONTRADICTED":
                unrecoverable.append(item)
                recovery_log.append({
                    "original_claim": claim_text,
                    "original_status": orig_status,
                    "recovered": False,
                    "reason": "Contradicted claim cannot be restored.",
                })
                continue

            extra_chunks = PaperVectorStore.score_and_retrieve(
                full_paper_chunks, claim_text, target_paper_id=paper_id, top_k=3, min_score=min_retrieval_score
            )
            if not extra_chunks:
                unrecoverable.append(item)
                recovery_log.append({
                    "original_claim": claim_text,
                    "original_status": orig_status,
                    "recovered": False,
                    "reason": "No supporting chunks found in full paper.",
                })
                continue

            # Re-verify original claim against expanded chunks first
            recheck = ClaimVerifier.verify_claim(claim_text, extra_chunks)
            if recheck["status"] == "SUPPORTED":
                recovered.append(recheck)
                recovery_log.append({
                    "original_claim": claim_text,
                    "original_status": orig_status,
                    "recovered_claim": claim_text,
                    "recovered_status": "SUPPORTED",
                    "recovered": True,
                    "reason": "Verified against expanded full-paper evidence.",
                })
                continue

            # Regenerate grounded claim strictly from top retrieved evidence sentence
            top_sents = ClaimVerifier.extract_claims(extra_chunks[0]["text"]) or [extra_chunks[0]["text"].strip()]
            regen_claim = top_sents[0].strip()
            regen_ver = ClaimVerifier.verify_claim(regen_claim, extra_chunks)
            if regen_ver["status"] == "SUPPORTED":
                recovered.append(regen_ver)
                recovery_log.append({
                    "original_claim": claim_text,
                    "original_status": orig_status,
                    "recovered_claim": regen_claim,
                    "recovered_status": "SUPPORTED",
                    "recovered": True,
                    "reason": "Regenerated strictly from retrieved evidence and re-verified.",
                })
            else:
                unrecoverable.append(item)
                recovery_log.append({
                    "original_claim": claim_text,
                    "original_status": orig_status,
                    "recovered": False,
                    "reason": "Re-verification after regeneration did not reach SUPPORTED.",
                })

        return {
            "attempted": len(rejected_claims),
            "recovered_count": len(recovered),
            "unrecoverable_count": len(unrecoverable),
            "recovered_claims": recovered,
            "unrecoverable_claims": unrecoverable,
            "recovery_log": recovery_log,
        }
