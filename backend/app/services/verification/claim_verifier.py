import re
from typing import Any, Dict, List, Set


class ClaimVerifier:
    """
    Claim-Level Verification Engine (Module 3).
    Decomposes generated answers into atomic factual claims, compares each claim
    against retrieved evidence chunks, detects unsupported or contradicted claims,
    and preserves verified evidence references.
    """

    _STOPWORDS: Set[str] = {
        "the", "and", "for", "that", "this", "with", "from", "are", "was", "were",
        "been", "have", "has", "had", "not", "but", "what", "which", "who", "when",
        "where", "how", "why", "into", "about", "using", "used", "paper", "study",
        "researchers", "authors", "proposed", "method", "approach", "model", "their",
        "they", "also", "such", "than", "then", "more", "most", "can", "could",
    }

    _NEGATION_WORDS: Set[str] = {
        "not", "never", "no", "none", "neither", "nor", "without", "failed", "lacks",
        "absent", "cannot", "avoid", "avoids", "avoided", "remove", "removes", "removed",
        "exclude", "excludes", "excluded", "unidirectional", "plain", "rather",
    }

    _ANTONYM_PAIRS = [
        ("bidirectional", "unidirectional"),
        ("combines", "removes"),
        ("combine", "remove"),
        ("uses", "avoids"),
        ("use", "avoid"),
        ("with", "without"),
        ("few", "millions"),
        ("increase", "decrease"),
        ("increases", "decreases"),
        ("higher", "lower"),
        ("outperform", "underperform"),
        ("superior", "inferior"),
    ]

    @staticmethod
    def _stem(w: str) -> str:
        for suf in ("ations", "tion", "ment", "ness", "ings", "ing", "ied", "ies", "ed", "es", "ly", "s"):
            if len(w) > len(suf) + 3 and w.endswith(suf):
                return w[:-len(suf)]
        return w

    @classmethod
    def extract_claims(cls, answer_text: str) -> List[str]:
        """Splits an answer into atomic factual sentences, skipping meta-notices and markdown headers."""
        if not answer_text or not answer_text.strip():
            return []

        clean_lines = []
        for line in answer_text.splitlines():
            stripped = line.strip()
            if not stripped:
                continue
            # Skip notice blockquotes, markdown headings, and boilerplate abstentions
            if stripped.startswith(">") or stripped.startswith("#"):
                continue
            stripped = re.sub(r"^[-*•\d+\.]+\s*", "", stripped)
            stripped = re.sub(r"\*\*(.*?)\*\*", r"\1", stripped)
            if len(stripped) > 15:
                clean_lines.append(stripped)

        joined = " ".join(clean_lines)
        sentences = re.split(r"(?<=[.!?])\s+", joined)
        claims = [s.strip() for s in sentences if len(s.strip()) > 15]
        return claims

    @classmethod
    def _content_tokens(cls, text: str) -> Set[str]:
        return {
            cls._stem(w) for w in re.findall(r"[a-z0-9]+", (text or "").lower())
            if len(w) > 2 and w not in cls._STOPWORDS
        }

    @staticmethod
    def _extract_numbers(text: str) -> Set[str]:
        return {n.rstrip("%") for n in re.findall(r"\b\d+(?:\.\d+)?%?", text or "")}

    @staticmethod
    def _extract_metric_numbers(text: str) -> Set[str]:
        # Decimal scores or percentages (e.g. 28.4, 91.9%, 3.57%)
        return {n.rstrip("%") for n in re.findall(r"\b(?:\d+\.\d+%?|\d+%)\b", text or "")}

    @staticmethod
    def _extract_named_entities(text: str) -> Set[str]:
        # Capitalized technical terms, acronyms, or dataset/model names (excluding sentence-initial common words)
        raw = re.findall(r"\b[A-Z][A-Za-z0-9\-]{2,}\b", text or "")
        ignore = {"The", "This", "That", "These", "Those", "However", "Moreover", "Furthermore", "Based", "According", "Paper"}
        return {r.lower() for r in raw if r not in ignore}

    @classmethod
    def verify_claim(cls, claim: str, chunks: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Verifies a single claim against retrieved evidence chunks."""
        if not chunks:
            return {
                "claim": claim,
                "status": "UNSUPPORTED",
                "evidence_excerpt": "",
                "section": "",
                "page": None,
                "match_score": 0.0,
            }

        claim_tokens = cls._content_tokens(claim)
        claim_nums = cls._extract_numbers(claim)
        claim_entities = cls._extract_named_entities(claim)
        claim_words_all = set(re.findall(r"[a-z0-9]+", claim.lower()))
        claim_has_neg = bool(claim_words_all.intersection(cls._NEGATION_WORDS))

        best_chunk = None
        best_score = -1.0
        best_contradiction = False
        best_raw_overlap = 0.0
        best_matched_count = 0

        for ch in chunks:
            ch_text = ch.get("text", "")
            ch_tokens = cls._content_tokens(ch_text)
            if not claim_tokens or not ch_tokens:
                continue

            overlap = len(claim_tokens.intersection(ch_tokens)) / len(claim_tokens)
            ch_nums = cls._extract_numbers(ch_text)
            ch_entities = cls._extract_named_entities(ch_text)

            # Check contradiction against the single best-matching sentence in the chunk
            # (prevents an unrelated sentence containing "not" or another number from false-flagging)
            ch_sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", ch_text) if s.strip()] or [ch_text]
            best_sent = max(
                ch_sents,
                key=lambda s: len(claim_tokens.intersection(cls._content_tokens(s))) / len(claim_tokens),
            )
            best_sent_tokens = cls._content_tokens(best_sent)
            best_sent_overlap = len(claim_tokens.intersection(best_sent_tokens)) / len(claim_tokens)
            best_sent_nums = cls._extract_numbers(best_sent)
            claim_metric_nums = cls._extract_metric_numbers(claim)
            best_sent_metric_nums = cls._extract_metric_numbers(best_sent)
            best_sent_words = set(re.findall(r"[a-z0-9]+", best_sent.lower()))
            best_sent_has_neg = bool(best_sent_words.intersection(cls._NEGATION_WORDS))

            antonym_conflict = any(
                (a in claim_words_all and b in best_sent_words) or (b in claim_words_all and a in best_sent_words)
                for a, b in cls._ANTONYM_PAIRS
            )
            ch_stemmed_entities = {cls._stem(e) for e in ch_entities}
            claim_stemmed_entities = {cls._stem(e) for e in claim_entities}
            entity_ok = True
            if claim_stemmed_entities and not claim_stemmed_entities.issubset(ch_tokens | ch_stemmed_entities):
                entity_ok = False
            num_ok = True
            if claim_nums and not claim_nums.issubset(ch_nums):
                num_ok = False

            metric_keywords = {"bleu", "accuracy", "precision", "recall", "error", "score", "glue", "squad", "auc", "rmse", "wer", "latency", "dice"}
            shared_metric_kw = bool(
                claim_tokens.intersection(metric_keywords).intersection(best_sent_tokens)
            )
            metric_num_conflict = bool(
                entity_ok
                and claim_metric_nums and best_sent_metric_nums
                and not claim_metric_nums.intersection(best_sent_metric_nums)
                and (shared_metric_kw or best_sent_overlap >= 0.45)
            )
            int_num_conflict = bool(
                entity_ok
                and claim_nums and best_sent_nums
                and not claim_nums.intersection(best_sent_nums)
                and not claim_metric_nums
                and best_sent_overlap >= 0.65
            )
            num_conflict = metric_num_conflict or int_num_conflict
            neg_conflict = bool(
                (best_sent_overlap >= 0.30 and (claim_has_neg != best_sent_has_neg))
                or (best_sent_overlap >= 0.30 and antonym_conflict)
            )
            is_contradicted = num_conflict or neg_conflict

            effective_score = overlap
            if not entity_ok:
                effective_score *= 0.72
            if not num_ok:
                effective_score *= 0.72

            matched_count = len(claim_tokens.intersection(ch_tokens))
            if effective_score > best_score:
                best_score = effective_score
                best_chunk = ch
                best_contradiction = is_contradicted
                best_raw_overlap = overlap
                best_matched_count = matched_count

        if not best_chunk:
            return {
                "claim": claim,
                "status": "UNSUPPORTED",
                "evidence_excerpt": "",
                "section": "",
                "page": None,
                "match_score": 0.0,
            }

        if best_contradiction:
            status = "CONTRADICTED"
        elif best_score >= 0.65:
            status = "SUPPORTED"
        elif best_score >= 0.28 or (best_raw_overlap >= 0.30 and best_matched_count >= 2):
            status = "PARTIALLY_SUPPORTED"
        else:
            status = "UNSUPPORTED"

        excerpt = best_chunk.get("text", "")
        return {
            "claim": claim,
            "status": status,
            "evidence_excerpt": excerpt[:220] + ("..." if len(excerpt) > 220 else ""),
            "section": best_chunk.get("section", ""),
            "page": best_chunk.get("page"),
            "match_score": round(max(0.0, best_score), 4),
        }

    @classmethod
    def verify_answer_claims(
        cls, answer_text: str, chunks: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Verifies all extracted claims and returns claim statuses, evidence coverage, and filtered text."""
        claims = cls.extract_claims(answer_text)
        if not claims:
            return {
                "claims": [],
                "supported_count": 0,
                "partially_supported_count": 0,
                "unsupported_count": 0,
                "contradicted_count": 0,
                "evidence_coverage": 0.0,
                "filtered_answer": answer_text,
            }

        verified_claims = [cls.verify_claim(c, chunks) for c in claims]
        sup = [c for c in verified_claims if c["status"] == "SUPPORTED"]
        part = [c for c in verified_claims if c["status"] == "PARTIALLY_SUPPORTED"]
        unsup = [c for c in verified_claims if c["status"] == "UNSUPPORTED"]
        contra = [c for c in verified_claims if c["status"] == "CONTRADICTED"]

        total = len(verified_claims)
        coverage = round((len(sup) + 0.5 * len(part)) / total, 4) if total > 0 else 0.0

        retained = [c["claim"] for c in verified_claims if c["status"] in ("SUPPORTED", "PARTIALLY_SUPPORTED")]
        filtered_answer = " ".join(retained).strip()

        return {
            "claims": verified_claims,
            "supported_count": len(sup),
            "partially_supported_count": len(part),
            "unsupported_count": len(unsup),
            "contradicted_count": len(contra),
            "evidence_coverage": coverage,
            "filtered_answer": filtered_answer,
        }


claim_verifier = ClaimVerifier()
