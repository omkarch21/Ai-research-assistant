from typing import Any, Dict, List, Tuple
try:
    import fitz  # PyMuPDF
except ImportError:
    fitz = None
from app.core.logging_config import logger
from app.services.pdf_engine.interfaces import IPDFParser


class PyMuPDFParser(IPDFParser):
    """PyMuPDF implementation of IPDFParser providing high-performance text and layout extraction."""

    def extract_pages_text(self, file_path: str) -> List[Tuple[int, str]]:
        pages_text = []
        if fitz is None:
            logger.warning("PyMuPDF (fitz) is not installed; skipping PyMuPDFParser text extraction.")
            return pages_text
        try:
            doc = fitz.open(file_path)
            for page_idx, page in enumerate(doc):
                text = page.get_text("text") or ""
                pages_text.append((page_idx + 1, text))
            doc.close()
        except Exception as e:
            logger.error(f"PyMuPDFParser failed on {file_path}: {str(e)}")
        return pages_text

    def extract_layout_blocks(self, file_path: str) -> List[Dict[str, Any]]:
        blocks_data = []
        if fitz is None:
            return blocks_data
        try:
            doc = fitz.open(file_path)
            for page_idx, page in enumerate(doc):
                # Extract text blocks with font metrics
                page_blocks = page.get_text("blocks")
                for b in page_blocks:
                    # b structure: (x0, y0, x1, y1, "text", block_no, block_type)
                    if len(b) >= 5 and b[4].strip():
                        blocks_data.append({
                            "page": page_idx + 1,
                            "bbox": (b[0], b[1], b[2], b[3]),
                            "text": b[4].strip(),
                            "block_type": b[6] if len(b) >= 7 else 0,
                        })
            doc.close()
        except Exception as e:
            logger.error(f"PyMuPDFParser layout extraction failed on {file_path}: {str(e)}")
        return blocks_data
