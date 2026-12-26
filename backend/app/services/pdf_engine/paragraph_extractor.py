"""
Paragraph-Preserving PDF Processing for Evidence Attribution (Phase 30).

Produces stable, document-ordered paragraph records with honest metadata
(section_title, page_number, page_range, bboxes, original_text vs retrieval_text)
without fabricating missing locations or merging unrelated paragraphs.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import hashlib
import json
import os
import re
from typing import Any, Dict, List, Optional, Tuple

try:
    import pymupdf  # PyMuPDF modern API
except ImportError:  # pragma: no cover
    try:
        import fitz as pymupdf  # type: ignore
    except ImportError:
        pymupdf = None  # type: ignore

from app.core.logging_config import logger
from app.services.pdf_engine.pdfplumber_parser import PdfPlumberParser
from app.services.pdf_engine.section_extractor import SectionExtractor


_PAGE_NUM_RE = re.compile(r"^(?:page\s+)?\d{1,4}(?:\s+of\s+\d{1,4})?$", re.IGNORECASE)
_CAPTION_RE = re.compile(r"^(?:figure|fig\.|table|algorithm|listing)\s+\d+", re.IGNORECASE)
_NUMBERED_HEADING_RE = re.compile(
    r"^(?:\d+(?:\.\d+){0,2}|[IVXLCDM]+|[A-Z])\.\s+[A-Z][A-Za-z0-9\s\-:,/]{2,80}$"
)


@dataclass
class ParagraphRecord:
    """Paragraph-level evidence unit preserving original text and provenance coordinates."""

    document_id: Optional[int]
    document_version: str
    paragraph_id: str
    document_order: int
    original_text: str
    retrieval_text: str
    section_title: Optional[str] = None
    page_number: Optional[int] = None
    page_range: Optional[List[int]] = None
    char_start: Optional[int] = None
    char_end: Optional[int] = None
    bboxes: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ParagraphExtractionResult:
    """Result of paragraph extraction including diagnostics and OCR detection."""

    document_id: Optional[int]
    document_version: str
    extraction_engine: str
    extraction_status: str  # "ok" | "ocr_required" | "empty_or_unusable"
    ocr_required: bool
    message: str
    page_count: int
    paragraphs: List[ParagraphRecord]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "document_id": self.document_id,
            "document_version": self.document_version,
            "extraction_engine": self.extraction_engine,
            "extraction_status": self.extraction_status,
            "ocr_required": self.ocr_required,
            "message": self.message,
            "page_count": self.page_count,
            "paragraph_count": len(self.paragraphs),
            "paragraphs": [p.to_dict() for p in self.paragraphs],
        }


class ParagraphExtractor:
    """Extracts reading-order paragraphs from uploaded PDFs or stored paper fallbacks."""

    @staticmethod
    def compute_document_version(file_path: Optional[str], fallback_text: str = "") -> str:
        """Compute SHA-256 digest of the backing PDF bytes or fallback text."""
        if file_path and os.path.exists(file_path):
            h = hashlib.sha256()
            with open(file_path, "rb") as fh:
                for chunk in iter(lambda: fh.read(65536), b""):
                    h.update(chunk)
            return h.hexdigest()
        return hashlib.sha256((fallback_text or "").encode("utf-8")).hexdigest()

    @staticmethod
    def normalize_retrieval_text(text: str) -> str:
        """Normalize text for lexical retrieval without altering stored original_text."""
        cleaned = re.sub(r"\s+", " ", (text or "").strip())
        return cleaned

    @staticmethod
    def _clean_extracted_block_text(text: str) -> str:
        """Normalize PDF line wraps and soft hyphenation while preserving paragraph wording."""
        norm = (text or "").replace("\r\n", "\n").replace("\r", "\n")
        norm = re.sub(r"([A-Za-z]{2,})-\n([a-z]{2,})", r"\1\2", norm)
        norm = re.sub(r"[ \t]*\n[ \t]*", " ", norm)
        norm = re.sub(r" {2,}", " ", norm)
        return norm.strip()

    @staticmethod
    def _detect_section_heading(text: str) -> Optional[str]:
        """Return clean section label if a short block matches an academic section heading."""
        candidate = (text or "").strip()
        if not candidate or len(candidate) > 100 or "\n" in candidate:
            return None
        if candidate.endswith((".", "!", "?", ";")):
            return None
        if _CAPTION_RE.match(candidate):
            return None
        if re.match(r"^(?:abstract|summary)\s*[:\-—]?$", candidate, re.IGNORECASE):
            return "Abstract"
        for sec_key, pattern in SectionExtractor.SECTION_PATTERNS.items():
            if re.match(pattern, candidate):
                return sec_key.replace("_", " ").title()
        if _NUMBERED_HEADING_RE.match(candidate):
            return candidate
        return None

    @staticmethod
    def _sort_blocks_reading_order(
        blocks: List[Dict[str, Any]], page_width: float
    ) -> List[Dict[str, Any]]:
        """
        Order blocks on a page in natural reading order, supporting two-column scientific PDFs.
        Full-width headers/titles stay in vertical position; side-by-side columns read left-to-right.
        """
        if not blocks or page_width <= 0:
            return sorted(blocks, key=lambda b: (round(b["bbox"][1], 1), round(b["bbox"][0], 1)))

        mid_x = page_width * 0.5
        left_cols: List[Dict[str, Any]] = []
        right_cols: List[Dict[str, Any]] = []
        wide_blocks: List[Dict[str, Any]] = []

        for b in blocks:
            x0, _, x1, _ = b["bbox"]
            width = x1 - x0
            if width > page_width * 0.58 or (x0 < mid_x - 12 and x1 > mid_x + 12):
                wide_blocks.append(b)
            elif ((x0 + x1) * 0.5) < mid_x:
                left_cols.append(b)
            else:
                right_cols.append(b)

        # Invoke two-column split when left and right columns actually coexist side-by-side vertically
        if len(left_cols) >= 1 and len(right_cols) >= 1:
            left_y_min = min(b["bbox"][1] for b in left_cols)
            left_y_max = max(b["bbox"][3] for b in left_cols)
            right_y_min = min(b["bbox"][1] for b in right_cols)
            right_y_max = max(b["bbox"][3] for b in right_cols)
            vertical_overlap = min(left_y_max, right_y_max) > max(left_y_min, right_y_min)
            if not vertical_overlap:
                return sorted(blocks, key=lambda b: (round(b["bbox"][1], 1), round(b["bbox"][0], 1)))

            left_cols.sort(key=lambda b: (round(b["bbox"][1], 1), round(b["bbox"][0], 1)))
            right_cols.sort(key=lambda b: (round(b["bbox"][1], 1), round(b["bbox"][0], 1)))
            wide_blocks.sort(key=lambda b: (round(b["bbox"][1], 1), round(b["bbox"][0], 1)))

            # Separate any full-width or top title blocks sitting cleanly above the columns
            top_cols = min(left_cols[0]["bbox"][1], right_cols[0]["bbox"][1])
            bot_cols = max(left_cols[-1]["bbox"][3], right_cols[-1]["bbox"][3])
            top_wide = [b for b in wide_blocks if b["bbox"][3] <= top_cols + 10]
            mid_wide = [b for b in wide_blocks if top_cols + 10 < b["bbox"][3] <= bot_cols + 10]
            bot_wide = [b for b in wide_blocks if b["bbox"][3] > bot_cols + 10]

            if mid_wide:
                return top_wide + sorted(
                    left_cols + right_cols + mid_wide,
                    key=lambda b: (
                        0 if ((b["bbox"][0] + b["bbox"][2]) * 0.5) < mid_x and (b["bbox"][2] - b["bbox"][0]) <= page_width * 0.58 else 1,
                        round(b["bbox"][1], 1),
                        round(b["bbox"][0], 1),
                    ),
                ) + bot_wide
            return top_wide + left_cols + right_cols + bot_wide

        return sorted(blocks, key=lambda b: (round(b["bbox"][1], 1), round(b["bbox"][0], 1)))

    @staticmethod
    def _normalize_header_footer_key(text: str) -> str:
        t = re.sub(r"\d+", "#", (text or "").strip().lower())
        return re.sub(r"\s+", " ", t)

    def extract_from_pdf(
        self,
        file_path: str,
        document_id: Optional[int] = None,
    ) -> ParagraphExtractionResult:
        """Extract ordered paragraphs with bounding boxes and page ranges from a PDF file."""
        doc_version = self.compute_document_version(file_path)

        if pymupdf is not None and file_path and os.path.exists(file_path):
            try:
                doc = pymupdf.open(file_path)
                page_count = len(doc)
                raw_page_blocks: List[Tuple[int, float, float, List[Dict[str, Any]], int]] = []
                margin_counts: Dict[str, int] = {}
                total_images = 0

                for page_idx, page in enumerate(doc):
                    page_num = page_idx + 1
                    rect = page.rect
                    pw, ph = float(rect.width), float(rect.height)
                    img_count = len(page.get_images(full=False))
                    total_images += img_count
                    blocks = page.get_text("blocks") or []
                    kept: List[Dict[str, Any]] = []
                    for b in blocks:
                        if len(b) < 5:
                            continue
                        b_type = b[6] if len(b) >= 7 else 0
                        if b_type != 0:
                            continue
                        txt = (b[4] or "").strip()
                        if not txt:
                            continue
                        x0, y0, x1, y1 = float(b[0]), float(b[1]), float(b[2]), float(b[3])
                        in_margin = ph > 0 and (y0 < ph * 0.08 or y1 > ph * 0.92)
                        if in_margin:
                            key = self._normalize_header_footer_key(txt)
                            margin_counts[key] = margin_counts.get(key, 0) + 1
                        kept.append({"bbox": [round(x0, 2), round(y0, 2), round(x1, 2), round(y1, 2)], "text": txt})
                    raw_page_blocks.append((page_num, pw, ph, kept, img_count))
                doc.close()

                # Identify conservative repeated headers/footers across >=3 pages (>=50% when >=4 pages)
                repeated_margin_keys = {
                    k
                    for k, cnt in margin_counts.items()
                    if cnt >= 3 and (page_count < 4 or cnt >= page_count * 0.5)
                }

                ordered_blocks: List[Dict[str, Any]] = []
                total_chars = 0
                for page_num, pw, ph, blocks, _ in raw_page_blocks:
                    filtered: List[Dict[str, Any]] = []
                    for b in blocks:
                        _, y0, _, y1 = b["bbox"]
                        in_margin = ph > 0 and (y0 < ph * 0.08 or y1 > ph * 0.92)
                        txt_single = re.sub(r"\s+", " ", b["text"].strip())
                        if in_margin and (
                            _PAGE_NUM_RE.match(txt_single)
                            or self._normalize_header_footer_key(txt_single) in repeated_margin_keys
                        ):
                            continue
                        filtered.append(b)
                        total_chars += len(txt_single)
                    for sb in self._sort_blocks_reading_order(filtered, pw):
                        ordered_blocks.append({"page": page_num, "bbox": sb["bbox"], "text": sb["text"]})

                if page_count > 0 and total_chars < 50:
                    ocr_flag = total_images > 0 or total_chars == 0
                    status = "ocr_required" if ocr_flag else "empty_or_unusable"
                    msg = (
                        "No usable extractable text layer found; this PDF appears to be scanned and requires OCR (OCR is unavailable in this environment)."
                        if ocr_flag
                        else "Extracted PDF text is empty or too short to form paragraphs."
                    )
                    return ParagraphExtractionResult(
                        document_id=document_id,
                        document_version=doc_version,
                        extraction_engine="pymupdf",
                        extraction_status=status,
                        ocr_required=ocr_flag,
                        message=msg,
                        page_count=page_count,
                        paragraphs=[],
                    )

                paragraphs = self._assemble_paragraphs_from_blocks(
                    ordered_blocks=ordered_blocks,
                    document_id=document_id,
                    doc_version=doc_version,
                )
                return ParagraphExtractionResult(
                    document_id=document_id,
                    document_version=doc_version,
                    extraction_engine="pymupdf",
                    extraction_status="ok" if paragraphs else "empty_or_unusable",
                    ocr_required=False,
                    message="Extracted reading-order paragraphs with layout coordinates."
                    if paragraphs
                    else "No readable paragraphs assembled from extracted text.",
                    page_count=page_count,
                    paragraphs=paragraphs,
                )
            except Exception as exc:
                logger.warning(f"PyMuPDF paragraph extraction fallback triggered on {file_path}: {exc}")

        # Fallback: pdfplumber plain page text
        return self._extract_from_plain_pages_fallback(file_path, document_id, doc_version)

    def _assemble_paragraphs_from_blocks(
        self,
        ordered_blocks: List[Dict[str, Any]],
        document_id: Optional[int],
        doc_version: str,
    ) -> List[ParagraphRecord]:
        """Group ordered text blocks into paragraphs with conservative cross-page continuation."""
        assembled: List[Dict[str, Any]] = []
        current_section: Optional[str] = None
        cursor = 0

        for blk in ordered_blocks:
            raw_txt = blk["text"]
            heading = self._detect_section_heading(raw_txt)
            if heading:
                current_section = heading
                continue

            cleaned = self._clean_extracted_block_text(raw_txt)
            if len(cleaned) < 2:
                continue

            page_num = blk["page"]
            bbox_entry = {"page": page_num, "bbox": blk["bbox"]}

            # Conservative multi-page continuation stitch ONLY across page boundary without sentence stop
            if assembled:
                prev = assembled[-1]
                prev_text = prev["text"]
                prev_end_page = prev["pages"][-1]
                is_cross_page = page_num == prev_end_page + 1
                prev_incomplete = not prev_text.endswith((".", "!", "?", ":", ";"))
                starts_lower = cleaned[0].islower()
                same_section = prev["section_title"] == current_section
                if is_cross_page and prev_incomplete and starts_lower and same_section:
                    prev["text"] = f"{prev_text} {cleaned}".strip()
                    if page_num not in prev["pages"]:
                        prev["pages"].append(page_num)
                    prev["bboxes"].append(bbox_entry)
                    continue

            assembled.append(
                {
                    "text": cleaned,
                    "section_title": current_section,
                    "pages": [page_num],
                    "bboxes": [bbox_entry],
                }
            )

        records: List[ParagraphRecord] = []
        for idx, item in enumerate(assembled):
            text = item["text"]
            start = cursor
            end = start + len(text)
            cursor = end + 2
            pages = item["pages"]
            records.append(
                ParagraphRecord(
                    document_id=document_id,
                    document_version=doc_version,
                    paragraph_id=f"P{idx}",
                    document_order=idx,
                    original_text=text,
                    retrieval_text=self.normalize_retrieval_text(text),
                    section_title=item["section_title"],
                    page_number=pages[0] if pages else None,
                    page_range=[pages[0], pages[-1]] if pages else None,
                    char_start=start,
                    char_end=end,
                    bboxes=item["bboxes"],
                )
            )
        return records

    def _extract_from_plain_pages_fallback(
        self,
        file_path: str,
        document_id: Optional[int],
        doc_version: str,
    ) -> ParagraphExtractionResult:
        pages = PdfPlumberParser().extract_pages_text(file_path) if file_path and os.path.exists(file_path) else []
        if not pages or sum(len(t or "") for _, t in pages) < 50:
            return ParagraphExtractionResult(
                document_id=document_id,
                document_version=doc_version,
                extraction_engine="pdfplumber",
                extraction_status="ocr_required" if pages else "empty_or_unusable",
                ocr_required=bool(pages),
                message=(
                    "No usable text layer extracted; scanned PDF requiring OCR."
                    if pages
                    else "PDF file unavailable or contains no readable text."
                ),
                page_count=len(pages),
                paragraphs=[],
            )

        records: List[ParagraphRecord] = []
        current_section: Optional[str] = None
        cursor = 0
        idx = 0
        for page_num, txt in pages:
            for block in re.split(r"\n\s*\n+", txt or ""):
                heading = self._detect_section_heading(block)
                if heading:
                    current_section = heading
                    continue
                cleaned = self._clean_extracted_block_text(block)
                if len(cleaned) < 2:
                    continue
                start = cursor
                end = start + len(cleaned)
                cursor = end + 2
                records.append(
                    ParagraphRecord(
                        document_id=document_id,
                        document_version=doc_version,
                        paragraph_id=f"P{idx}",
                        document_order=idx,
                        original_text=cleaned,
                        retrieval_text=self.normalize_retrieval_text(cleaned),
                        section_title=current_section,
                        page_number=page_num,
                        page_range=[page_num, page_num],
                        char_start=start,
                        char_end=end,
                        bboxes=[],
                    )
                )
                idx += 1

        return ParagraphExtractionResult(
            document_id=document_id,
            document_version=doc_version,
            extraction_engine="pdfplumber",
            extraction_status="ok" if records else "empty_or_unusable",
            ocr_required=False,
            message="Extracted paragraphs via pdfplumber fallback without bounding boxes.",
            page_count=len(pages),
            paragraphs=records,
        )

    def extract_from_stored_paper(self, paper: Any) -> ParagraphExtractionResult:
        """
        Resolve ParagraphExtractionResult for a Paper ORM instance:
        1. Cached structured_content['paragraphs'] (verified/rebound to paper.id)
        2. Backing PDF on disk if present
        3. Legacy fallback from structured_content['sections'] + abstract (never fabricates pages/bboxes)
        """
        paper_id = getattr(paper, "id", None)
        file_path = getattr(paper, "file_path", None)
        raw_sc = getattr(paper, "structured_content", None) or ""
        sc: Dict[str, Any] = {}
        if raw_sc:
            try:
                parsed = json.loads(raw_sc)
                if isinstance(parsed, dict):
                    sc = parsed
            except Exception:
                sc = {}

        cached_meta = sc.get("paragraph_extraction")
        cached_paras = sc.get("paragraphs")
        if isinstance(cached_paras, list) and cached_paras:
            doc_ver = (
                (cached_meta or {}).get("document_version")
                or cached_paras[0].get("document_version")
                or self.compute_document_version(file_path, raw_sc)
            )
            records = [
                ParagraphRecord(
                    document_id=paper_id,
                    document_version=doc_ver,
                    paragraph_id=str(p.get("paragraph_id") or f"P{i}"),
                    document_order=int(p.get("document_order", i)),
                    original_text=str(p.get("original_text", "")),
                    retrieval_text=str(
                        p.get("retrieval_text")
                        or self.normalize_retrieval_text(str(p.get("original_text", "")))
                    ),
                    section_title=p.get("section_title"),
                    page_number=p.get("page_number"),
                    page_range=p.get("page_range"),
                    char_start=p.get("char_start"),
                    char_end=p.get("char_end"),
                    bboxes=list(p.get("bboxes") or []),
                )
                for i, p in enumerate(cached_paras)
                if str(p.get("original_text", "")).strip()
            ]
            if records:
                return ParagraphExtractionResult(
                    document_id=paper_id,
                    document_version=doc_ver,
                    extraction_engine=str((cached_meta or {}).get("extraction_engine", "cached")),
                    extraction_status="ok",
                    ocr_required=False,
                    message="Loaded cached paragraph records.",
                    page_count=int(getattr(paper, "page_count", 0) or (cached_meta or {}).get("page_count", 0)),
                    paragraphs=records,
                )

        if file_path and os.path.exists(file_path):
            return self.extract_from_pdf(file_path=file_path, document_id=paper_id)

        # Legacy text fallback when backing PDF file is absent (e.g., seeded/legacy DB entries)
        parts: List[Tuple[Optional[str], Optional[int], str]] = []
        abstract = (getattr(paper, "abstract", None) or "").strip()
        if abstract:
            parts.append(("Abstract", None, abstract))

        sections = sc.get("sections", {})
        section_pages = sc.get("section_pages", {})
        if isinstance(sections, dict):
            for sec_key, sec_txt in sections.items():
                if sec_key.lower() in {"title", "authors", "abstract", "references"}:
                    continue
                if isinstance(sec_txt, str) and sec_txt.strip():
                    sec_label = sec_key.replace("_", " ").title()
                    pg = section_pages.get(sec_key) if isinstance(section_pages, dict) else None
                    parts.append((sec_label, int(pg) if isinstance(pg, int) and pg > 0 else None, sec_txt.strip()))

        fallback_raw = "\n\n".join(txt for _, _, txt in parts)
        doc_ver = self.compute_document_version(None, fallback_raw or getattr(paper, "title", ""))
        records: List[ParagraphRecord] = []
        cursor = 0
        idx = 0
        for sec_label, pg, block_txt in parts:
            for chunk in re.split(r"\n\s*\n+", block_txt):
                cleaned = self._clean_extracted_block_text(chunk)
                if not cleaned:
                    continue
                start = cursor
                end = start + len(cleaned)
                cursor = end + 2
                records.append(
                    ParagraphRecord(
                        document_id=paper_id,
                        document_version=doc_ver,
                        paragraph_id=f"P{idx}",
                        document_order=idx,
                        original_text=cleaned,
                        retrieval_text=self.normalize_retrieval_text(cleaned),
                        section_title=sec_label,
                        page_number=pg,
                        page_range=[pg, pg] if pg else None,
                        char_start=start,
                        char_end=end,
                        bboxes=[],
                    )
                )
                idx += 1

        return ParagraphExtractionResult(
            document_id=paper_id,
            document_version=doc_ver,
            extraction_engine="legacy_structured_fallback",
            extraction_status="ok" if records else "empty_or_unusable",
            ocr_required=False,
            message="Derived paragraphs from stored structured sections."
            if records
            else "No extractable paragraphs available for this document.",
            page_count=int(getattr(paper, "page_count", 0) or 0),
            paragraphs=records,
        )


paragraph_extractor = ParagraphExtractor()
