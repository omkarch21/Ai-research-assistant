from app.models.paper import Paper


class CitationFormatter:
    """Citation formatting engine supporting IEEE, APA, BibTeX, and MLA standards."""

    @staticmethod
    def format_citation(paper: Paper, style: str, index: int = 1) -> str:
        authors = paper.authors or "Unknown Authors"
        year = paper.publication_year or "2024"
        title = paper.title
        journal = paper.journal or "Scientific Literature"
        doi = paper.doi or ""

        style_upper = style.upper()

        if style_upper == "IEEE":
            # IEEE: [1] A. Author, "Title of paper," Journal, vol. x, year. DOI: xx
            doi_str = f" doi: {doi}." if doi else "."
            return f"[{index}] {authors}, \"{title},\" {journal}, {year}{doi_str}"

        elif style_upper == "APA":
            # APA: Author, A. (Year). Title of paper. Journal Name. https://doi.org/xx
            doi_str = f" https://doi.org/{doi}" if doi else ""
            return f"{authors} ({year}). {title}. {journal}.{doi_str}"

        elif style_upper == "BIBTEX":
            # BibTeX format
            cite_key = f"paper_{paper.id}_{year}"
            return (
                f"@article{{{cite_key},\n"
                f"  author = {{{authors}}},\n"
                f"  title = {{{title}}},\n"
                f"  journal = {{{journal}}},\n"
                f"  year = {{{year}}},\n"
                f"  doi = {{{doi}}}\n"
                f"}}"
            )

        elif style_upper == "MLA":
            # MLA: Author. "Title of Paper." Journal Name, vol. x, 2024, doi.
            return f"{authors}. \"{title}.\" {journal}, {year}."

        # Default to IEEE fallback
        return f"[{index}] {authors}, \"{title},\" {journal}, {year}."
