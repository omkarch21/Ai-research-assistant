import re
from typing import Any, Dict, List
try:
    import fitz  # PyMuPDF
except ImportError:
    fitz = None
import pdfplumber
from app.core.logging_config import logger
from app.services.pdf_engine.interfaces import IMediaExtractor


class MediaExtractor(IMediaExtractor):
    """Figure and Table extractor utilizing PyMuPDF and pdfplumber."""

    def extract_figures(self, file_path: str) -> List[Dict[str, Any]]:
        figures = []
        if fitz is None:
            return figures
        try:
            doc = fitz.open(file_path)
            for page_idx, page in enumerate(doc):
                text = page.get_text("text") or ""
                # Search for Figure captions (e.g. Figure 1: Architecture of proposed model)
                captions = re.findall(
                    r"(?:Fig(?:ure)?\.?\s*\d+[\.\:]\s*[^\n]+)", text, re.IGNORECASE
                )
                
                images = page.get_images(full=True)
                for img_idx, img in enumerate(images):
                    caption_text = captions[img_idx] if img_idx < len(captions) else f"Figure on page {page_idx + 1}"
                    figures.append({
                        "figure_id": len(figures) + 1,
                        "page": page_idx + 1,
                        "caption": caption_text.strip(),
                        "image_index": img[0],
                        "width": img[2],
                        "height": img[3],
                    })
            doc.close()
        except Exception as e:
            logger.warning(f"Figure extraction warning on {file_path}: {str(e)}")

        return figures

    def extract_tables(self, file_path: str) -> List[Dict[str, Any]]:
        tables_data = []
        try:
            with pdfplumber.open(file_path) as pdf:
                for page_idx, page in enumerate(pdf.pages):
                    extracted_tables = page.extract_tables()
                    for t_idx, table_matrix in enumerate(extracted_tables):
                        if not table_matrix or len(table_matrix) < 1:
                            continue
                        
                        # Clean cell nulls
                        cleaned_rows = [
                            [str(cell).strip() if cell else "" for cell in row]
                            for row in table_matrix
                        ]

                        tables_data.append({
                            "table_id": len(tables_data) + 1,
                            "page": page_idx + 1,
                            "rows_count": len(cleaned_rows),
                            "cols_count": len(cleaned_rows[0]) if cleaned_rows else 0,
                            "headers": cleaned_rows[0] if len(cleaned_rows) > 0 else [],
                            "data": cleaned_rows[1:] if len(cleaned_rows) > 1 else [],
                        })
        except Exception as e:
            logger.warning(f"Table extraction warning on {file_path}: {str(e)}")

        return tables_data
