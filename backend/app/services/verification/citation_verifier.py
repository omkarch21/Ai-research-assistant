import re
from typing import Any, Dict, List
from app.models.paper import Paper


class CitationVerifier:
    """
    Citation Verification Engine (Module 4).
    Validates that cited documents exist, page numbers fall within actual PDF bounds,
    and cited excerpts are genuinely grounded in the retrieved document chunks.
    """

    @staticmethod
    def _token_overlap(text_a: str, text_b: str) -> float:
        toks_a = {w for w in re.findall(r"[a-z0-9]+", (text_a or "").lower()) if len(w) > 2}
        toks_b = {w for w in re.findall(r"[a-z0-9]+", (text_b or "").lower()) if len(w) > 2}
        if not toks_a or not toks_b:
            return 0.0
        return len(toks_a.intersection(toks_b)) / len(toks_a)

    @classmethod
    def verify_citations(
        cls,
        citations: List[Dict[str, Any]],
        paper: Paper,
        chunks: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """Validates citations against the target paper metadata and retrieved chunks."""
        if not paper or not getattr(paper, "id", None):
            return {
                "valid_citations": [],
                "rejected_citations": citations,
                "citation_validity_rate": 0.0,
                "warnings": ["Target document record does not exist; all citations rejected."],
            }

        page_count = getattr(paper, "page_count", 0) or 0
        corpus_text = " ".join(
            [getattr(paper, "abstract", "") or ""] + [c.get("text", "") for c in chunks]
        )

        valid_citations: List[Dict[str, Any]] = []
        rejected_citations: List[Dict[str, Any]] = []
        warnings: List[str] = []

        for cit in citations:
            page = cit.get("page")
            excerpt = (cit.get("excerpt") or "").strip()

            # 1. Validate page number against actual PDF page count
            if page is not None:
                if not isinstance(page, int) or page < 1 or (page_count > 0 and page > page_count):
                    rejected_citations.append({**cit, "rejection_reason": f"Invalid page number {page} (document has {page_count} pages)."})
                    warnings.append(f"Rejected citation with invalid page number ({page}).")
                    continue

            # 2. Validate excerpt grounding in actual paper text/chunks
            if excerpt and corpus_text.strip():
                clean_excerpt = excerpt.rstrip(".")
                in_corpus = clean_excerpt.lower()[:60] in corpus_text.lower()
                overlap = cls._token_overlap(clean_excerpt, corpus_text)
                if not in_corpus and overlap < 0.45:
                    rejected_citations.append({**cit, "rejection_reason": "Cited excerpt not grounded in retrieved paper content."})
                    warnings.append(f"Rejected ungrounded citation in section '{cit.get('section', 'Unknown')}'.")
                    continue

            valid_citations.append(cit)

        total = len(citations)
        validity_rate = round(len(valid_citations) / total, 4) if total > 0 else 0.0

        return {
            "valid_citations": valid_citations,
            "rejected_citations": rejected_citations,
            "citation_validity_rate": validity_rate,
            "warnings": warnings,
        }


citation_verifier = CitationVerifier()
