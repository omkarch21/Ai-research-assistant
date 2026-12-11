import json
from types import SimpleNamespace
from app.services.chat_engine.context_retriever import ContextRetriever
from app.services.pdf_engine.engine import IntelligentPDFEngine
from app.services.pdf_engine.section_extractor import SectionExtractor


def test_section_extractor_skips_boilerplate_and_dehyphenates():
    """Verify title/author extraction skips arXiv/preprint watermarks and rejoins hyphenated words."""
    pages = [
        (
            1,
            "arXiv:2401.12345v1 [cs.CL] 15 Jan 2024\n"
            "Preprint. Under review.\n"
            "Graph-Based Retrieval for Scientific Literature\n"
            "Alice Smith, Bob Jones\n"
            "Abstract\n"
            "We propose a graph-based retrieval architecture that improves multi-\n"
            "document synthesis accuracy across scientific corpora.\n"
            "Keywords: retrieval, scientific NLP, graph networks\n"
            "1. Introduction\n"
            "Scientific literature is growing rapidly.",
        )
    ]
    extractor = SectionExtractor()
    sections, section_pages = extractor.extract_sections_with_pages(pages)

    assert sections["title"] == "Graph-Based Retrieval for Scientific Literature"
    assert sections["authors"] == "Alice Smith, Bob Jones"
    assert "multi-document" not in sections["abstract"]
    assert "multidocument" in sections["abstract"]
    assert sections["keywords"] == "retrieval, scientific NLP, graph networks"
    assert section_pages["abstract"] == 1
    assert section_pages["introduction"] == 1


def test_section_extractor_avoids_false_positive_body_lines_and_tracks_pages():
    """Verify mid-sentence wrapped lines like 'Results indicate...' do not trigger false section splits."""
    pages = [
        (
            1,
            "Efficient Neural Parsing\n"
            "Jane Doe\n"
            "Abstract\n"
            "This paper studies neural parsing with structured constraints and long context.\n"
            "I. INTRODUCTION\n"
            "Prior work struggles with long documents.\n"
            "Results indicate that naive chunking loses cross-page structure.",
        ),
        (
            2,
            "2. Related Work\n"
            "Dataset preprocessing is often overlooked in prior benchmarks.\n"
            "3. Proposed Methodology\n"
            "We introduce a hierarchical encoder over document sections.",
        ),
        (
            3,
            "4. Experiments and Results\n"
            "We evaluate on PubMedQA and SciFact datasets.\n"
            "5. Conclusion and Future Work\n"
            "Our approach improves section coherence.\n"
            "References\n"
            "[1] Vaswani et al., 2017.",
        ),
    ]
    extractor = SectionExtractor()
    sections, section_pages = extractor.extract_sections_with_pages(pages)

    # 'Results indicate...' inside Introduction must remain in introduction, not trigger 'results'
    assert "Results indicate that naive chunking" in sections["introduction"]
    # 'Dataset preprocessing...' inside Related Work must remain in related_work, not trigger 'dataset'
    assert "Dataset preprocessing is often overlooked" in sections["related_work"]
    assert sections["dataset"] == ""

    assert "hierarchical encoder" in sections["methodology"]
    assert "PubMedQA" in sections["experiments"]
    assert "section coherence" in sections["conclusion"]
    assert "Vaswani" in sections["references"]

    assert section_pages["introduction"] == 1
    assert section_pages["related_work"] == 2
    assert section_pages["methodology"] == 2
    assert section_pages["experiments"] == 3
    assert section_pages["conclusion"] == 3
    assert section_pages["references"] == 3


def test_context_retriever_uses_section_pages_for_citations():
    """Verify ContextRetriever propagates real section_pages into returned citation objects."""
    structured = {
        "sections": {
            "introduction": "This study investigates automated theorem proving in lean environments.",
            "methodology": "We train a transformer policy with Monte Carlo tree search over proof states.",
            "results": "Our solver achieves 62.4% pass rate on miniF2F benchmark.",
        },
        "section_pages": {
            "introduction": 1,
            "methodology": 3,
            "results": 6,
        },
    }
    mock_paper = SimpleNamespace(
        title="Neural Theorem Proving",
        authors="A. Researcher",
        journal="NeurIPS",
        conference="",
        publication_year=2025,
        page_count=9,
        abstract="We study automated theorem proving.",
        structured_content=json.dumps(structured),
        ai_analysis="",
    )

    context, citations = ContextRetriever.retrieve_relevant_context(
        mock_paper, query="Explain the methodology and Monte Carlo tree search", top_k=2
    )

    assert "METHODOLOGY" in context
    meth_citations = [c for c in citations if c["section"] == "Methodology"]
    assert len(meth_citations) == 1
    assert meth_citations[0]["page"] == 3


def test_intelligent_pdf_engine_graceful_recovery_on_missing_file():
    """Verify IntelligentPDFEngine recovers gracefully without crashing on invalid paths."""
    engine = IntelligentPDFEngine()
    result = engine.process_pdf("nonexistent_file_phase6.pdf")

    assert "metadata" in result
    assert "sections" in result
    assert "section_pages" in result
    assert "figures" in result
    assert "tables" in result
    assert result["metadata"]["total_pages"] == 0
