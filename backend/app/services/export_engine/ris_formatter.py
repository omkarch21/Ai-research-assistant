from app.models.paper import Paper


class RISFormatter:
    """RIS Citation Format generator compatible with EndNote, Zotero, and Mendeley."""

    @staticmethod
    def format_ris_record(paper: Paper) -> str:
        authors = paper.authors or "Unknown"
        title = paper.title
        year = paper.publication_year or "2024"
        journal = paper.journal or "Scientific Literature"
        doi = paper.doi or ""

        ris_lines = [
            "TY  - JOUR",
            f"TI  - {title}",
        ]

        # Add author lines
        for author in authors.split(","):
            if author.strip():
                ris_lines.append(f"AU  - {author.strip()}")

        ris_lines.extend([
            f"PY  - {year}",
            f"JO  - {journal}",
        ])

        if doi:
            ris_lines.append(f"DO  - {doi}")

        if paper.abstract:
            # Clean newlines for RIS abstract field
            clean_abstract = paper.abstract.replace("\n", " ")
            ris_lines.append(f"AB  - {clean_abstract[:500]}")

        ris_lines.append("ER  -\n")
        return "\n".join(ris_lines)
