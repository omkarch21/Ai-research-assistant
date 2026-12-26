from typing import Any, Dict, List, Tuple
import pypdf
from app.core.logging_config import logger
from app.services.pdf_engine.media_extractor import MediaExtractor
from app.services.pdf_engine.paragraph_extractor import paragraph_extractor
from app.services.pdf_engine.pdfplumber_parser import PdfPlumberParser
from app.services.pdf_engine.pymupdf_parser import PyMuPDFParser
from app.services.pdf_engine.section_extractor import SectionExtractor


class IntelligentPDFEngine:
    """
    Intelligent PDF Processing Engine following SOLID design principles.
    Orchestrates multi-tier page parsing (PyMuPDF -> pdfplumber -> pypdf),
    page-aware section extraction, figures, and tables with graceful recovery.
    """

    def __init__(self):
        self.pymupdf_parser = PyMuPDFParser()
        self.pdfplumber_parser = PdfPlumberParser()
        self.section_extractor = SectionExtractor()
        self.media_extractor = MediaExtractor()

    @staticmethod
    def _extract_with_pypdf(file_path: str) -> List[Tuple[int, str]]:
        """Third-tier fallback parser using pure-Python pypdf."""
        pages_text: List[Tuple[int, str]] = []
        try:
            reader = pypdf.PdfReader(file_path)
            for idx, page in enumerate(reader.pages):
                pages_text.append((idx + 1, page.extract_text() or ""))
        except Exception as e:
            logger.error(f"pypdf fallback parser failed on {file_path}: {str(e)}")
        return pages_text

    def process_pdf(self, file_path: str) -> Dict[str, Any]:
        """
        Processes a scientific paper PDF and returns structured JSON hierarchy.
        Guaranteed to recover gracefully and never crash on malformed PDFs.
        """
        logger.info(f"Processing PDF with Intelligent Engine: {file_path}")

        # 1. Extract pages text using primary PyMuPDF -> pdfplumber -> pypdf fallback chain
        extraction_engine = "pymupdf"
        pages_text = self.pymupdf_parser.extract_pages_text(file_path)

        if not pages_text or sum(len(txt) for _, txt in pages_text) < 50:
            logger.info("PyMuPDF produced minimal text; falling back to pdfplumber_parser.")
            extraction_engine = "pdfplumber"
            pages_text = self.pdfplumber_parser.extract_pages_text(file_path)

        if not pages_text or sum(len(txt) for _, txt in pages_text) < 50:
            logger.info("pdfplumber produced minimal text; falling back to pypdf.")
            extraction_engine = "pypdf"
            pages_text = self._extract_with_pypdf(file_path)

        # 2. Extract sections with page tracking
        section_pages: Dict[str, int] = {}
        try:
            if hasattr(self.section_extractor, "extract_sections_with_pages"):
                sections, section_pages = self.section_extractor.extract_sections_with_pages(pages_text)
            else:
                sections = self.section_extractor.extract_sections(pages_text)
        except Exception as e:
            logger.error(f"Section extraction exception for {file_path}: {str(e)}")
            sections = {
                "title": "Extraction Fallback Title",
                "abstract": "Could not automatically segment abstract.",
            }

        # 3. Extract Figures & Tables
        try:
            figures = self.media_extractor.extract_figures(file_path)
        except Exception as e:
            logger.warning(f"Figures extraction failed: {str(e)}")
            figures = []

        try:
            tables = self.media_extractor.extract_tables(file_path)
        except Exception as e:
            logger.warning(f"Tables extraction failed: {str(e)}")
            tables = []

        # 4. Extract reading-order paragraph representation for structured attribution
        try:
            para_result = paragraph_extractor.extract_from_pdf(file_path)
            para_dict = para_result.to_dict()
        except Exception as e:
            logger.warning(f"Paragraph extraction failed gracefully for {file_path}: {str(e)}")
            para_dict = {
                "document_version": "",
                "extraction_engine": extraction_engine,
                "extraction_status": "empty_or_unusable",
                "ocr_required": False,
                "message": f"Paragraph extraction unavailable: {str(e)}",
                "page_count": len(pages_text),
                "paragraph_count": 0,
                "paragraphs": [],
            }

        # 5. Construct complete structured JSON output
        structured_data = {
            "metadata": {
                "title": sections.get("title", ""),
                "authors": sections.get("authors", ""),
                "abstract": sections.get("abstract", ""),
                "keywords": sections.get("keywords", ""),
                "total_pages": len(pages_text),
                "total_figures": len(figures),
                "total_tables": len(tables),
                "extraction_engine": extraction_engine,
            },
            "sections": {
                "introduction": sections.get("introduction", ""),
                "related_work": sections.get("related_work", ""),
                "methodology": sections.get("methodology", ""),
                "dataset": sections.get("dataset", ""),
                "experiments": sections.get("experiments", ""),
                "results": sections.get("results", ""),
                "discussion": sections.get("discussion", ""),
                "conclusion": sections.get("conclusion", ""),
                "future_work": sections.get("future_work", ""),
                "references": sections.get("references", ""),
            },
            "section_pages": section_pages,
            "figures": figures,
            "tables": tables,
            "paragraphs": para_dict["paragraphs"],
            "paragraph_extraction": {
                "document_version": para_dict["document_version"],
                "extraction_engine": para_dict["extraction_engine"],
                "extraction_status": para_dict["extraction_status"],
                "ocr_required": para_dict["ocr_required"],
                "message": para_dict["message"],
                "page_count": para_dict["page_count"],
                "paragraph_count": para_dict["paragraph_count"],
            },
        }

        return structured_data


pdf_engine = IntelligentPDFEngine()
