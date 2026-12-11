from dataclasses import dataclass, asdict
from typing import Any, Dict, List
from app.services.prompt_framework.anti_hallucination import UNAVAILABLE_INFO_RESPONSE
from app.services.verification.claim_verifier import ClaimVerifier


@dataclass
class AtomicClaimRecord:
    """Phase 11.3D: Structured atomic claim record with provenance and verification metadata."""

    claim_id: str
    claim_text: str
    source_document: str
    supporting_evidence: str
    section: str
    page: Any
    verification_classification: str
    confidence_score: float

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class EvidenceConstrainedGenerator:
    """
    Phase 11.3: Evidence-Constrained Extractive/Grounded Synthesis Engine.
    Generates atomic factual claims strictly from retrieved paper chunks,
    abstaining cleanly when evidence is absent instead of inventing filler claims.
    """

    @staticmethod
    def synthesize_grounded_claims(
        paper_title: str,
        retrieved_chunks: List[Dict[str, Any]],
        max_claims: int = 6,
        min_chunk_score: float = 0.08,
    ) -> Dict[str, Any]:
        valid_chunks = [c for c in retrieved_chunks if c.get("score", 0.0) >= min_chunk_score and c.get("text")]
        if not valid_chunks:
            return {
                "answer": UNAVAILABLE_INFO_RESPONSE,
                "abstained": True,
                "atomic_claims": [],
            }

        atomic_records: List[AtomicClaimRecord] = []
        seen_texts = set()
        claim_idx = 1

        for ch in valid_chunks:
            sents = ClaimVerifier.extract_claims(ch["text"]) or [ch["text"].strip()]
            for sent in sents:
                s_clean = sent.strip()
                if len(s_clean) < 15 or s_clean.lower() in seen_texts:
                    continue
                seen_texts.add(s_clean.lower())
                ver = ClaimVerifier.verify_claim(s_clean, valid_chunks)
                if ver["status"] in ("SUPPORTED", "PARTIALLY_SUPPORTED"):
                    atomic_records.append(
                        AtomicClaimRecord(
                            claim_id=f"C{claim_idx:03d}",
                            claim_text=s_clean,
                            source_document=paper_title,
                            supporting_evidence=ver.get("evidence_excerpt") or ch["text"][:200],
                            section=ch.get("section", "Body"),
                            page=ch.get("page") or 1,
                            verification_classification=ver["status"],
                            confidence_score=ver.get("match_score", 0.0),
                        )
                    )
                    claim_idx += 1
                if len(atomic_records) >= max_claims:
                    break
            if len(atomic_records) >= max_claims:
                break

        if not atomic_records:
            return {
                "answer": UNAVAILABLE_INFO_RESPONSE,
                "abstained": True,
                "atomic_claims": [],
            }

        return {
            "answer": " ".join(r.claim_text for r in atomic_records),
            "abstained": False,
            "atomic_claims": [r.to_dict() for r in atomic_records],
        }
