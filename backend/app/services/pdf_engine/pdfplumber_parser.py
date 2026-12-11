from typing import Any, Dict, List, Tuple
import pdfplumber
from app.core.logging_config import logger
from app.services.pdf_engine.interfaces import IPDFParser


class PdfPlumberParser(IPDFParser):
    """pdfplumber implementation of IPDFParser used for layout verification and table structure."""

    def extract_pages_text(self, file_path: str) -> List[Tuple[int, str]]:
        pages_text = []
        try:
            with pdfplumber.open(file_path) as pdf:
                for idx, page in enumerate(pdf.pages):
                    text = page.extract_text() or ""
                    pages_text.append((idx + 1, text))
        except Exception as e:
            logger.error(f"PdfPlumberParser failed on {file_path}: {str(e)}")
        return pages_text

    def extract_layout_blocks(self, file_path: str) -> List[Dict[str, Any]]:
        blocks = []
        try:
            with pdfplumber.open(file_path) as pdf:
                for idx, page in enumerate(pdf.pages):
                    words = page.extract_words()
                    if words:
                        blocks.append({
                            "page": idx + 1,
                            "word_count": len(words),
                            "sample_text": " ".join([w["text"] for w in words[:20]]),
                        })
        except Exception as e:
            logger.error(f"PdfPlumberParser layout extraction failed on {file_path}: {str(e)}")
        return blocks
