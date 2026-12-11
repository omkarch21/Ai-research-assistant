import re
from typing import Dict, List, Tuple
from app.services.pdf_engine.interfaces import ISectionExtractor


class SectionExtractor(ISectionExtractor):
    """Academic section segmenter mapping paper text into structured sections with page tracking."""

    # Standalone line-anchored heading patterns (supports Arabic/Roman numbering and combined headings)
    _NUM_PREFIX = r"(?:(?:\d+(?:\.\d+)*|[IVXLCDM]+|[A-Z])\.?\s+)?"
    SECTION_PATTERNS = {
        "introduction": rf"^\s*{_NUM_PREFIX}(?:INTRODUCTION|Introduction)\s*[:\-—]?\s*$",
        "related_work": rf"^\s*{_NUM_PREFIX}(?:RELATED\s+WORK|Related\s+Work|BACKGROUND(?:\s+AND\s+RELATED\s+WORK)?|Background(?:\s+and\s+Related\s+Work)?|LITERATURE\s+REVIEW|Literature\s+Review)\s*[:\-—]?\s*$",
        "methodology": rf"^\s*{_NUM_PREFIX}(?:METHODOLOGY|Methodology|METHODS?|Methods?|MATERIALS\s+AND\s+METHODS|Materials\s+and\s+Methods|PROPOSED\s+(?:METHOD|METHODOLOGY|APPROACH|FRAMEWORK|SYSTEM)|Proposed\s+(?:Method|Methodology|Approach|Framework|System)|SYSTEM\s+ARCHITECTURE|System\s+Architecture|MODEL\s+ARCHITECTURE|Model\s+Architecture|APPROACH|Approach)\s*[:\-—]?\s*$",
        "dataset": rf"^\s*{_NUM_PREFIX}(?:DATASETS?|Datasets?|DATA\s+COLLECTION|Data\s+Collection|BENCHMARK\s+DATASETS?|Benchmark\s+Datasets?|DATA\s+AND\s+PREPROCESSING|Data\s+and\s+Preprocessing)\s*[:\-—]?\s*$",
        "experiments": rf"^\s*{_NUM_PREFIX}(?:EXPERIMENTS?(?:\s+AND\s+RESULTS)?|Experiments?(?:\s+and\s+Results)?|EXPERIMENTAL\s+(?:SETUP|DESIGN|EVALUATION|SETTINGS?)|Experimental\s+(?:Setup|Design|Evaluation|Settings?)|EVALUATION\s+SETUP|Evaluation\s+Setup)\s*[:\-—]?\s*$",
        "results": rf"^\s*{_NUM_PREFIX}(?:RESULTS?(?:\s+AND\s+DISCUSSION)?|Results?(?:\s+and\s+Discussion)?|EXPERIMENTAL\s+RESULTS?|Experimental\s+Results?|PERFORMANCE\s+EVALUATION|Performance\s+Evaluation|EMPIRICAL\s+RESULTS?|Empirical\s+Results?)\s*[:\-—]?\s*$",
        "discussion": rf"^\s*{_NUM_PREFIX}(?:DISCUSSION|Discussion|ABLATION\s+STUDY|Ablation\s+Study|ANALYSIS(?:\s+AND\s+DISCUSSION)?|Analysis(?:\s+and\s+Discussion)?)\s*[:\-—]?\s*$",
        "conclusion": rf"^\s*{_NUM_PREFIX}(?:CONCLUSIONS?(?:\s+AND\s+FUTURE\s+WORK)?|Conclusions?(?:\s+and\s+Future\s+Work)?|CONCLUDING\s+REMARKS|Concluding\s+Remarks|SUMMARY\s+AND\s+CONCLUSIONS?|Summary\s+and\s+Conclusions?)\s*[:\-—]?\s*$",
        "future_work": rf"^\s*{_NUM_PREFIX}(?:FUTURE\s+WORK|Future\s+Work|FUTURE\s+DIRECTIONS|Future\s+Directions|LIMITATIONS?(?:\s+AND\s+FUTURE\s+(?:WORK|DIRECTIONS))?|Limitations?(?:\s+and\s+Future\s+(?:Work|Directions))?)\s*[:\-—]?\s*$",
        "references": rf"^\s*{_NUM_PREFIX}(?:REFERENCES|References|BIBLIOGRAPHY|Bibliography)\s*[:\-—]?\s*$",
    }

    _BOILERPLATE_PREFIXES = (
        "arxiv:",
        "preprint",
        "under review",
        "published as",
        "proceedings of",
        "copyright",
        "ieee ",
        "acm ",
        "doi:",
        "http://",
        "https://",
        "accepted at",
    )

    @staticmethod
    def _clean_page_text(text: str) -> str:
        """Normalizes line endings and rejoins hyphenated line-break words."""
        normalized = text.replace("\r\n", "\n").replace("\r", "\n")
        # Rejoin words split across lines with hyphenation (e.g., "trans-\nformer" -> "transformer")
        normalized = re.sub(r"([A-Za-z]{2,})-\n([a-z]{2,})", r"\1\2", normalized)
        return normalized

    @staticmethod
    def _offset_to_page(offset: int, page_spans: List[Tuple[int, int, int]]) -> int:
        """Maps a character offset in full_text back to its 1-based page number."""
        for start, end, page_num in page_spans:
            if start <= offset < end:
                return page_num
        return page_spans[-1][2] if page_spans else 1

    def extract_sections(self, pages_text: List[Tuple[int, str]]) -> Dict[str, str]:
        """Segments pages text into academic paper sections (ISectionExtractor interface)."""
        sections, _ = self.extract_sections_with_pages(pages_text)
        return sections

    def extract_sections_with_pages(
        self, pages_text: List[Tuple[int, str]]
    ) -> Tuple[Dict[str, str], Dict[str, int]]:
        """
        Segments pages text into structured academic sections and tracks the starting page number
        for each detected section.
        """
        cleaned_pages: List[Tuple[int, str]] = [
            (page_num, self._clean_page_text(text or "")) for page_num, text in pages_text
        ]

        # Build full_text while tracking exact character spans for each page
        full_parts: List[str] = []
        page_spans: List[Tuple[int, int, int]] = []
        cursor = 0
        for idx, (page_num, text) in enumerate(cleaned_pages):
            if idx > 0:
                full_parts.append("\n")
                cursor += 1
            start = cursor
            full_parts.append(text)
            cursor += len(text)
            page_spans.append((start, cursor, page_num))

        full_text = "".join(full_parts)

        sections: Dict[str, str] = {
            "title": "",
            "authors": "",
            "abstract": "",
            "keywords": "",
            "introduction": "",
            "related_work": "",
            "methodology": "",
            "dataset": "",
            "experiments": "",
            "results": "",
            "discussion": "",
            "conclusion": "",
            "future_work": "",
            "references": "",
        }
        section_pages: Dict[str, int] = {}

        # 1. Header parsing for Title & Authors (skipping preprint/arXiv watermarks)
        raw_lines = [line.strip() for line in full_text.split("\n") if line.strip()]
        header_lines = [
            line
            for line in raw_lines[:15]
            if not line.lower().startswith(self._BOILERPLATE_PREFIXES)
            and len(line) > 2
        ]
        if header_lines:
            sections["title"] = header_lines[0][:300]
            if len(header_lines) > 1:
                candidate_author = header_lines[1]
                if not re.match(r"^(?:abstract|introduction|keywords)\b", candidate_author, re.IGNORECASE):
                    sections["authors"] = candidate_author[:300]

        # 2. Extract Abstract
        abstract_match = re.search(
            r"(?:^|\n)\s*(?:ABSTRACT|Abstract)\s*[:\—\-]?\s*\n?([\s\S]{40,3000}?)(?=\n\s*(?:1\.?\s+|I\.?\s+|Keywords|Key\s+words|Index\s+Terms|INTRODUCTION|Introduction)\b)",
            full_text,
            re.IGNORECASE,
        )
        if abstract_match:
            sections["abstract"] = re.sub(r"\s+", " ", abstract_match.group(1).strip())
            section_pages["abstract"] = self._offset_to_page(abstract_match.start(), page_spans)

        # 3. Extract Keywords
        kw_match = re.search(
            r"(?:^|\n)\s*(?:Keywords|Key\s+words|Index\s+Terms)\s*[:\—\-]+\s*([^\n]+)",
            full_text,
            re.IGNORECASE,
        )
        if kw_match:
            sections["keywords"] = kw_match.group(1).strip().rstrip(".")
            section_pages["keywords"] = self._offset_to_page(kw_match.start(), page_spans)

        # 4. Extract standard sections using line-anchored boundary search
        keys = [
            "introduction",
            "related_work",
            "methodology",
            "dataset",
            "experiments",
            "results",
            "discussion",
            "conclusion",
            "future_work",
            "references",
        ]

        matches: List[Tuple[int, str]] = []
        for key in keys:
            pattern = self.SECTION_PATTERNS[key]
            match = re.search(pattern, full_text, re.IGNORECASE | re.MULTILINE)
            if match:
                matches.append((match.start(), key))

        # Sort matches by position in text
        matches.sort(key=lambda x: x[0])

        for i, (start_idx, key) in enumerate(matches):
            end_idx = matches[i + 1][0] if i + 1 < len(matches) else len(full_text)
            raw_content = full_text[start_idx:end_idx].strip()

            # Remove section header title line from content
            sec_lines = raw_content.split("\n")
            if len(sec_lines) > 1:
                content = "\n".join(sec_lines[1:]).strip()
            else:
                content = raw_content

            sections[key] = content[:10000]  # Cap per section to prevent bloated fields
            section_pages[key] = self._offset_to_page(start_idx, page_spans)

        return sections, section_pages
