import json
import re
from typing import Any, Dict, List, Tuple
from app.models.paper import Paper
from app.services.chat_engine.vector_store import DocumentChunk, PaperChunker, PaperVectorStore


class ContextRetriever:
    """Chunk-based Evidence-Grounded RAG Retriever scoped strictly to the target paper."""

    @staticmethod
    def _tokenize(text: str) -> List[str]:
        return [w for w in re.findall(r"\w+", text.lower()) if len(w) > 2]

    @classmethod
    def build_paper_chunks(cls, paper: Paper) -> List[DocumentChunk]:
        """Extracts sentence-aware overlapping chunks from all available paper sections."""
        paper_id = getattr(paper, "id", None) or 0
        page_count = getattr(paper, "page_count", 0) or 0
        chunks: List[DocumentChunk] = []

        # 1. Abstract chunks
        if getattr(paper, "abstract", None):
            chunks.extend(
                PaperChunker.chunk_text(
                    paper_id=paper_id,
                    section="Abstract",
                    text=paper.abstract,
                    page=1 if page_count > 0 else None,
                )
            )

        # 2. Structured PDF sections (with page tracking)
        if getattr(paper, "structured_content", None):
            try:
                sc = json.loads(paper.structured_content)
                sections = sc.get("sections", {})
                section_pages = sc.get("section_pages", {})
                if isinstance(sections, dict):
                    for sec_name, text in sections.items():
                        if sec_name.lower() == "references":
                            continue
                        if text and len(text.strip()) > 30:
                            page_num = section_pages.get(sec_name) if isinstance(section_pages, dict) else None
                            chunks.extend(
                                PaperChunker.chunk_text(
                                    paper_id=paper_id,
                                    section=sec_name.replace("_", " ").title(),
                                    text=text.strip(),
                                    page=page_num,
                                )
                            )
                elif isinstance(sections, list):
                    for item in sections:
                        if isinstance(item, dict) and item.get("content"):
                            chunks.extend(
                                PaperChunker.chunk_text(
                                    paper_id=paper_id,
                                    section=item.get("section_title") or "Section",
                                    text=item["content"].strip(),
                                    page=item.get("page_number"),
                                )
                            )
            except Exception:
                pass

        # 2b. Direct PDF page fallback if structured_content missed main body (e.g., IEEE Roman-numeral headers)
        body_chars = sum(len(c.text) for c in chunks)
        if body_chars < 500 and getattr(paper, "file_path", None):
            try:
                from app.services.pdf_engine.pdfplumber_parser import PdfPlumberParser

                pages = PdfPlumberParser().extract_pages_text(paper.file_path)
                for pg, txt in pages:
                    if not txt or len(txt.strip()) < 30:
                        continue
                    clean_txt = txt.strip()
                    ref_idx = clean_txt.find("\nREFERENCES\n")
                    if ref_idx != -1:
                        clean_txt = clean_txt[:ref_idx].strip()
                    if len(clean_txt) >= 30:
                        chunks.extend(
                            PaperChunker.chunk_text(
                                paper_id=paper_id,
                                section=f"Page {pg}",
                                text=clean_txt,
                                page=pg,
                            )
                        )
                    if ref_idx != -1:
                        break
            except Exception:
                pass

        # 3. Cached AI analysis fields (secondary fallback chunks)
        if getattr(paper, "ai_analysis", None):
            try:
                ai_data = json.loads(paper.ai_analysis)
                if isinstance(ai_data, dict):
                    for field in ["methodology", "dataset_analysis", "results", "research_gap", "future_scope"]:
                        val = ai_data.get(field)
                        if val and isinstance(val, str) and len(val.strip()) > 30:
                            chunks.extend(
                                PaperChunker.chunk_text(
                                    paper_id=paper_id,
                                    section=field.replace("_", " ").title(),
                                    text=val.strip(),
                                    page=None,
                                )
                            )
            except Exception:
                pass

        return chunks

    @classmethod
    def retrieve_chunks(
        cls, paper: Paper, query: str, top_k: int = 5, min_score: float = 0.0
    ) -> List[Dict[str, Any]]:
        """Retrieves top-k vector-scored chunks strictly from the target paper."""
        paper_id = getattr(paper, "id", None) or 0
        chunks = cls.build_paper_chunks(paper)
        if not chunks:
            return []
        return PaperVectorStore.score_and_retrieve(
            chunks=chunks,
            query=query,
            target_paper_id=paper_id,
            top_k=top_k,
            min_score=min_score,
        )

    @classmethod
    def retrieve_relevant_context(
        cls, paper: Paper, query: str, top_k: int = 4, max_chars: int = 8000
    ) -> Tuple[str, List[Dict[str, Any]]]:
        """
        Retrieves top-k evidence chunks via TF-IDF vector scoring, formatting context
        and grounded citations while preserving backward compatibility.
        """
        selected = cls.retrieve_chunks(paper, query, top_k=top_k, min_score=0.0)
        if not selected:
            fallback_text = getattr(paper, "abstract", None) or f"Paper title: {paper.title}"
            return fallback_text, []

        context_parts = [f"# Paper Title: {paper.title}"]
        if getattr(paper, "authors", None):
            context_parts.append(f"Authors: {paper.authors}")
        if getattr(paper, "journal", None) or getattr(paper, "conference", None):
            venue = getattr(paper, "journal", None) or getattr(paper, "conference", None)
            year = getattr(paper, "publication_year", None) or "N/A"
            context_parts.append(f"Venue: {venue} ({year})")

        citations: List[Dict[str, Any]] = []
        current_len = sum(len(p) for p in context_parts)

        for s in selected:
            excerpt_len = min(2000, max_chars - current_len)
            if excerpt_len <= 60:
                break
            snippet = s["text"][:excerpt_len]
            page_label = f" (Page {s['page']})" if s.get("page") else ""
            context_parts.append(f"\n--- Section: {s['section'].upper()}{page_label} ---\n{snippet}")
            current_len += len(snippet)

            citations.append(
                {
                    "section": s["section"],
                    "page": s["page"],
                    "excerpt": snippet[:200] + "..." if len(snippet) > 200 else snippet,
                    "relevance_score": s["score"],
                }
            )

        full_context = "\n\n".join(context_parts)
        return full_context, citations


context_retriever = ContextRetriever()
