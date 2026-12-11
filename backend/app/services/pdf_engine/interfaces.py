from abc import ABC, abstractmethod
from typing import Any, Dict, List, Tuple


class IPDFParser(ABC):
    """Interface for PDF Text & Layout Extractors following Single Responsibility Principle."""

    @abstractmethod
    def extract_pages_text(self, file_path: str) -> List[Tuple[int, str]]:
        """Extracts (page_number, text) list from PDF."""
        pass

    @abstractmethod
    def extract_layout_blocks(self, file_path: str) -> List[Dict[str, Any]]:
        """Extracts structured text blocks with font sizes and positions."""
        pass


class ISectionExtractor(ABC):
    """Interface for Segmenting Document into Academic Sections."""

    @abstractmethod
    def extract_sections(self, pages_text: List[Tuple[int, str]]) -> Dict[str, str]:
        """Segments pages text into academic paper sections."""
        pass


class IMediaExtractor(ABC):
    """Interface for Extracting Figures and Tables."""

    @abstractmethod
    def extract_figures(self, file_path: str) -> List[Dict[str, Any]]:
        """Extracts figure captions, bounding boxes, and locations."""
        pass

    @abstractmethod
    def extract_tables(self, file_path: str) -> List[Dict[str, Any]]:
        """Extracts tabular data matrices."""
        pass
