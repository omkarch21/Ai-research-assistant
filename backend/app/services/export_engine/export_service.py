import csv
import io
import json
from typing import List, Tuple
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from app.models.paper import Paper
from app.schemas.export import ExportRequest
from app.services.review_generator.citation_formatter import CitationFormatter
from app.services.export_engine.ris_formatter import RISFormatter


class ExportService:
    """Universal Multi-Format and Batch Export Engine."""

    def export_papers(
        self, db: Session, user_id: int, req: ExportRequest
    ) -> Tuple[bytes, str, str]:
        """
        Exports requested paper(s) in specified format.
        Returns: (file_bytes, media_type, filename)
        """
        papers = (
            db.query(Paper)
            .filter(Paper.id.in_(req.paper_ids), Paper.user_id == user_id)
            .all()
        )

        if not papers:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No research papers found for the specified IDs.",
            )

        fmt = req.export_format.lower()
        is_batch = len(papers) > 1

        if fmt == "bibtex":
            bib_text = "\n\n".join(
                [CitationFormatter.format_citation(p, "BibTeX", i + 1) for i, p in enumerate(papers)]
            )
            filename = f"literature_citations_batch.bib" if is_batch else f"paper_{papers[0].id}.bib"
            return bib_text.encode("utf-8"), "application/x-bibtex", filename

        elif fmt == "ris":
            ris_text = "\n\n".join([RISFormatter.format_ris_record(p) for p in papers])
            filename = f"literature_references_batch.ris" if is_batch else f"paper_{papers[0].id}.ris"
            return ris_text.encode("utf-8"), "application/x-research-info-systems", filename

        elif fmt == "json":
            data_list = []
            for p in papers:
                p_dict = {
                    "id": p.id,
                    "title": p.title,
                    "authors": p.authors,
                    "abstract": p.abstract,
                    "keywords": p.keywords,
                    "publication_year": p.publication_year,
                    "journal": p.journal,
                    "doi": p.doi,
                    "ai_analysis": json.loads(p.ai_analysis) if p.ai_analysis else None,
                }
                data_list.append(p_dict)
            json_bytes = json.dumps(data_list if is_batch else data_list[0], indent=2).encode("utf-8")
            filename = f"literature_batch_export.json" if is_batch else f"paper_{papers[0].id}.json"
            return json_bytes, "application/json", filename

        elif fmt == "csv":
            output = io.StringIO()
            writer = csv.writer(output)
            writer.writerow(["ID", "Title", "Authors", "Publication Year", "Journal", "DOI", "Keywords", "Abstract"])
            for p in papers:
                writer.writerow([p.id, p.title, p.authors, p.publication_year, p.journal, p.doi, p.keywords, p.abstract])
            filename = f"literature_matrix_batch.csv" if is_batch else f"paper_{papers[0].id}.csv"
            return output.getvalue().encode("utf-8"), "text/csv", filename

        elif fmt == "markdown":
            md_lines = []
            for idx, p in enumerate(papers, 1):
                md_lines.append(f"# {idx}. {p.title}")
                md_lines.append(f"**Authors:** {p.authors or 'Unknown'} ({p.publication_year or 'N/A'})\n")
                md_lines.append(f"**Journal:** {p.journal or 'N/A'} | **DOI:** {p.doi or 'N/A'}\n")
                md_lines.append(f"## Abstract\n{p.abstract or 'N/A'}\n")

                if req.include_sections and p.structured_content:
                    try:
                        sc = json.loads(p.structured_content)
                        md_lines.append("## Extracted Section Structure")
                        for sec_name, text in sc.get("sections", {}).items():
                            md_lines.append(f"### {sec_name.upper()}\n{text}\n")
                    except Exception:
                        pass
                md_lines.append("\n---\n")

            md_content = "\n".join(md_lines)
            filename = f"literature_batch_export.md" if is_batch else f"paper_{papers[0].id}.md"
            return md_content.encode("utf-8"), "text/markdown", filename

        elif fmt == "docx":
            doc = docx.Document()
            doc.add_heading("Scientific Literature Batch Export", level=0)
            for p in papers:
                doc.add_heading(p.title, level=1)
                p_meta = doc.add_paragraph()
                p_meta.add_run(f"Authors: {p.authors} ({p.publication_year or 'N/A'})\nJournal: {p.journal or 'N/A'}").italic = True
                
                doc.add_heading("Abstract", level=2)
                doc.add_paragraph(p.abstract or "N/A")

                if req.include_references:
                    doc.add_heading("Citation Reference", level=2)
                    doc.add_paragraph(CitationFormatter.format_citation(p, "IEEE"))

            output = io.BytesIO()
            doc.save(output)
            output.seek(0)
            filename = f"literature_batch_export.docx" if is_batch else f"paper_{papers[0].id}.docx"
            return output.getvalue(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document", filename

        # Default PDF / HTML-styled fallback
        pdf_html = []
        pdf_html.append(f"<html><head><style>body{{font-family:sans-serif;padding:20px;}} h1{{color:#1e3a8a;}} h2{{color:#2563eb;}}</style></head><body>")
        pdf_html.append(f"<h1>Scientific Literature Report ({len(papers)} Papers)</h1>")
        for p in papers:
            pdf_html.append(f"<h2>{p.title}</h2>")
            pdf_html.append(f"<p><b>Authors:</b> {p.authors} ({p.publication_year})</p>")
            pdf_html.append(f"<p><b>Abstract:</b> {p.abstract}</p>")
            pdf_html.append("<hr/>")
        pdf_html.append("</body></html>")

        pdf_bytes = "\n".join(pdf_html).encode("utf-8")
        filename = f"literature_batch_export.pdf" if is_batch else f"paper_{papers[0].id}.pdf"
        return pdf_bytes, "application/pdf", filename


export_service = ExportService()
