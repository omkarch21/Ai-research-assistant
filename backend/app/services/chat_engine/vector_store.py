import math
import re
from collections import Counter
from dataclasses import dataclass
from typing import Any, Dict, List, Optional


@dataclass
class DocumentChunk:
    """Represents an indexed text chunk grounded to a specific paper, section, and page."""

    chunk_id: str
    paper_id: int
    section: str
    page: Optional[int]
    text: str


class PaperChunker:
    """Splits paper sections into overlapping sentence-aware chunks preserving source metadata."""

    @staticmethod
    def _split_sentences(text: str) -> List[str]:
        parts = re.split(r"(?<=[.!?])\s+", text.strip())
        return [p.strip() for p in parts if p.strip()]

    @classmethod
    def chunk_text(
        cls,
        paper_id: int,
        section: str,
        text: str,
        page: Optional[int] = None,
        max_chars: int = 500,
    ) -> List[DocumentChunk]:
        cleaned = re.sub(r"\s+", " ", (text or "").strip())
        if len(cleaned) < 20:
            return []

        sentences = cls._split_sentences(cleaned)
        if not sentences:
            sentences = [cleaned]

        chunks: List[DocumentChunk] = []
        current_sents: List[str] = []
        current_len = 0
        chunk_idx = 0

        for sent in sentences:
            if current_sents and (current_len + len(sent) + 1 > max_chars):
                chunk_text = " ".join(current_sents).strip()
                chunks.append(
                    DocumentChunk(
                        chunk_id=f"p{paper_id}_{section.lower().replace(' ', '_')}_{chunk_idx}",
                        paper_id=paper_id,
                        section=section,
                        page=page,
                        text=chunk_text,
                    )
                )
                chunk_idx += 1
                # Keep 1-sentence overlap for cross-boundary continuity
                overlap = current_sents[-1]
                current_sents = [overlap, sent] if len(overlap) < max_chars // 2 else [sent]
                current_len = sum(len(s) for s in current_sents) + len(current_sents)
            else:
                current_sents.append(sent)
                current_len += len(sent) + 1

        if current_sents:
            chunk_text = " ".join(current_sents).strip()
            chunks.append(
                DocumentChunk(
                    chunk_id=f"p{paper_id}_{section.lower().replace(' ', '_')}_{chunk_idx}",
                    paper_id=paper_id,
                    section=section,
                    page=page,
                    text=chunk_text,
                )
            )

        return chunks


class PaperVectorStore:
    """
    Lightweight TF-IDF cosine-similarity vector store scoped strictly by paper_id.
    Prevents cross-document contamination and requires zero external vector DB dependencies.
    """

    _STOPWORDS = {
        "the", "and", "for", "that", "this", "with", "from", "are", "was", "were",
        "been", "have", "has", "had", "not", "but", "what", "which", "who", "when",
        "where", "how", "why", "into", "about", "using", "used", "paper", "study",
    }

    @staticmethod
    def _stem(w: str) -> str:
        for suf in ("ations", "tion", "ment", "ness", "ings", "ing", "ied", "ies", "ed", "es", "ly", "s"):
            if len(w) > len(suf) + 3 and w.endswith(suf):
                return w[:-len(suf)]
        return w

    @classmethod
    def tokenize(cls, text: str) -> List[str]:
        tokens = re.findall(r"[a-z0-9]+", (text or "").lower())
        return [cls._stem(t) for t in tokens if len(t) > 2 and t not in cls._STOPWORDS]

    @classmethod
    def score_and_retrieve(
        cls,
        chunks: List[DocumentChunk],
        query: str,
        target_paper_id: int,
        top_k: int = 5,
        min_score: float = 0.0,
    ) -> List[Dict[str, Any]]:
        """
        Indexes chunks for target_paper_id only, computes TF-IDF cosine similarity + section bonus,
        and returns top_k ranked evidence dicts.
        """
        scoped_chunks = [c for c in chunks if c.paper_id == target_paper_id]
        if not scoped_chunks:
            return []

        q_tokens = cls.tokenize(query)
        if not q_tokens:
            q_tokens = re.findall(r"[a-z0-9]+", (query or "").lower())

        doc_tokens_list = [cls.tokenize(f"{c.section} {c.text}") for c in scoped_chunks]
        num_docs = len(doc_tokens_list)

        # Document frequency across scoped chunks
        df: Counter = Counter()
        for tokens in doc_tokens_list:
            for tok in set(tokens):
                df[tok] += 1

        def _tfidf(tokens: List[str]) -> Dict[str, float]:
            if not tokens:
                return {}
            tf = Counter(tokens)
            total = len(tokens)
            vec: Dict[str, float] = {}
            for tok, cnt in tf.items():
                idf = math.log((num_docs + 1) / (df.get(tok, 0) + 1)) + 1.0
                vec[tok] = (cnt / total) * idf
            return vec

        q_vec = _tfidf(q_tokens)
        q_norm = math.sqrt(sum(v * v for v in q_vec.values())) or 1e-9
        q_set = set(q_tokens)
        avg_dl = (sum(len(dt) for dt in doc_tokens_list) / num_docs) or 1.0
        k1, b = 1.5, 0.75

        scored: List[Dict[str, Any]] = []
        for chunk, d_tokens in zip(scoped_chunks, doc_tokens_list):
            d_vec = _tfidf(d_tokens)
            d_norm = math.sqrt(sum(v * v for v in d_vec.values())) or 1e-9
            dot = sum(q_vec.get(t, 0.0) * d_vec.get(t, 0.0) for t in q_vec)
            cosine = dot / (q_norm * d_norm) if dot > 0 else 0.0

            # BM25 lexical term-saturation score (normalized to [0, 1])
            d_tf = Counter(d_tokens)
            dl = len(d_tokens) or 1
            bm25_raw = 0.0
            for qt in q_set:
                f = d_tf.get(qt, 0)
                if f > 0:
                    idf_bm = math.log((num_docs - df.get(qt, 0) + 0.5) / (df.get(qt, 0) + 0.5) + 1.0)
                    bm25_raw += idf_bm * (f * (k1 + 1.0)) / (f + k1 * (1.0 - b + b * (dl / avg_dl)))
            bm25_norm = min(1.0, bm25_raw / max(1.0, 2.5 * len(q_set)))

            # Section-title alignment boost
            sec_tokens = set(cls.tokenize(chunk.section))
            sec_overlap = len(q_set.intersection(sec_tokens))
            hybrid_score = (0.55 * cosine) + (0.45 * bm25_norm)
            combined_score = min(1.0, hybrid_score + (0.12 * sec_overlap))

            if combined_score >= min_score:
                scored.append(
                    {
                        "chunk_id": chunk.chunk_id,
                        "paper_id": chunk.paper_id,
                        "section": chunk.section,
                        "page": chunk.page,
                        "text": chunk.text,
                        "score": round(combined_score, 4),
                    }
                )

        scored.sort(key=lambda x: x["score"], reverse=True)
        return scored[:top_k]
