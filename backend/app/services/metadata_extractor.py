import os
import re
from typing import Dict, Any, Optional
import pypdf
from app.core.logging_config import logger


def extract_pdf_metadata(file_path: str, original_filename: str) -> Dict[str, Any]:
    """
    Extracts metadata automatically from a research paper PDF file.
    Utilizes PyPDF metadata dictionary + fallback regex heuristics on page text.
    """
    metadata: Dict[str, Any] = {
        "title": os.path.splitext(original_filename)[0].replace("_", " ").replace("-", " ").title(),
        "authors": "Unknown Authors",
        "abstract": "",
        "keywords": "",
        "publication_year": None,
        "journal": "",
        "conference": "",
        "doi": "",
        "page_count": 0,
    }

    try:
        reader = pypdf.PdfReader(file_path)
        metadata["page_count"] = len(reader.pages)

        # 1. Inspect PyPDF metadata object if available
        if reader.metadata:
            info = reader.metadata
            if info.title and len(info.title.strip()) > 3:
                metadata["title"] = info.title.strip()
            if info.author and len(info.author.strip()) > 2:
                metadata["authors"] = info.author.strip()
            if info.subject:
                metadata["abstract"] = info.subject.strip()

        # Extract text from first 2 pages for Regex heuristic analysis
        first_pages_text = ""
        for i in range(min(2, len(reader.pages))):
            try:
                page_text = reader.pages[i].extract_text() or ""
                first_pages_text += page_text + "\n"
            except Exception:
                pass

        if first_pages_text:
            # 2. Extract DOI via regex pattern
            doi_match = re.search(r"10\.\d{4,9}/[-._;()/:A-Za-z0-9]+", first_pages_text)
            if doi_match:
                # Clean trailing punctuation from DOI
                doi_str = doi_match.group(0).rstrip(".,;")
                metadata["doi"] = doi_str

            # 3. Extract Abstract section via Regex
            abstract_match = re.search(
                r"(?:abstract|Abstract)[\s\:\—\-]+([\s\S]{50,1200}?)(?=\n\s*(?:1\s+|1\.\s+|Keywords|INTRODUCTION|Introduction|Key\s+words))",
                first_pages_text,
                re.IGNORECASE,
            )
            if abstract_match:
                raw_abstract = abstract_match.group(1).strip()
                # Clean up newlines & excessive spacing
                cleaned_abstract = re.sub(r"\s+", " ", raw_abstract)
                metadata["abstract"] = cleaned_abstract[:1500]

            # 4. Extract Keywords
            keywords_match = re.search(
                r"(?:Keywords|Key words|Index Terms)[\s\:\—\-]+([^\n\.]+)",
                first_pages_text,
                re.IGNORECASE,
            )
            if keywords_match:
                metadata["keywords"] = keywords_match.group(1).strip()

            # 5. Extract Publication Year (1990 - current year)
            years = re.findall(r"\b(19[9][0-9]|20[0-2][0-9])\b", first_pages_text)
            if years:
                # Pick the most frequently mentioned or first realistic year
                metadata["publication_year"] = int(years[0])

            # 6. Extract Journal / Publisher heuristic
            journal_match = re.search(
                r"\b(IEEE|ACM|Springer|Elsevier|Nature|Science|ArXiv|PLOS|BioMed|Taylor\s+\&\s+Francis)\b",
                first_pages_text,
                re.IGNORECASE,
            )
            if journal_match:
                metadata["journal"] = journal_match.group(1).strip()

            # 7. Fallback title heuristic if metadata title was generic or empty
            if metadata["title"].lower().startswith("paper") or metadata["title"].lower().startswith("untitled") or len(metadata["title"]) < 5:
                lines = [l.strip() for l in first_pages_text.split("\n") if len(l.strip()) > 5]
                if lines:
                    # First prominent non-empty line often contains the title
                    metadata["title"] = lines[0][:300]

            # 8. Smart Heuristic Author Extraction if PyPDF author metadata was empty or "Unknown Authors"
            if metadata["authors"] == "Unknown Authors" or len(metadata["authors"]) < 3 or "latex" in metadata["authors"].lower():
                lines = [l.strip() for l in first_pages_text.split("\n") if len(l.strip()) > 2]
                author_lines = []
                in_header = False
                for line in lines[:20]:
                    l_lower = line.lower()
                    if "abstract" in l_lower or "introduction" in l_lower or "keywords" in l_lower:
                        break
                    if metadata["title"].lower()[:15] in l_lower:
                        in_header = True
                        continue
                    if in_header:
                        if not any(w in l_lower for w in ["university", "department", "school", "laboratory", "institute", "email", "@", "http", "doi", "vol"]):
                            # Lines immediately after title without institutional markers are usually author names
                            if re.search(r"\b[A-Z][a-z]+", line) and len(line) < 120:
                                author_lines.append(line)

                if author_lines:
                    cleaned_authors = ", ".join(author_lines[:2])
                    # Remove affiliation numbers (e.g. 1, 2, *)
                    cleaned_authors = re.sub(r"[\d\*†‡]", "", cleaned_authors)
                    metadata["authors"] = cleaned_authors.strip()

    except Exception as e:
        logger.warning(f"Error during metadata extraction for {original_filename}: {str(e)}")

    return metadata
