import pytest
from app.models.paper import Paper
from app.services.ai_engine.fallback_synthesizer import generate_heuristic_ai_analysis
from app.services.chat_engine.chat_service import chat_service
from app.services.comparison_engine.comparison_service import comparison_service
from app.services.review_generator.review_service import review_service
from app.services.gap_engine.gap_service import gap_service


def test_fallback_synthesizer_grounding_and_transparency():
    """Verify fallback synthesizer grounds content in paper title/abstract and marks fallback metadata."""
    title = "Quantum Annealing for Combinatorial Portfolio Optimization"
    abstract = (
        "Quantum computing provides speedups for complex optimization problems. "
        "We propose a hybrid quantum-classical algorithm tested on stock return datasets. "
        "Empirical benchmarks demonstrate 2.4x speedup over simulated annealing."
    )
    keywords = "Quantum Computing, Portfolio Optimization, Annealing"

    analysis = generate_heuristic_ai_analysis(title, abstract, keywords, method_name="Proposed")

    # 1. Fallback transparency
    assert analysis.get("is_fallback") is True
    assert "fallback_notice" in analysis
    assert "Offline Fallback" in analysis["fallback_notice"]
    assert analysis["confidence_score"] is None  # Never claim a calibrated numerical confidence in offline mode
    assert "confidence_note" in analysis

    # 2. Domain grounding: should NOT contain hardcoded SQuAD, ImageNet, or Legal claims
    analysis_str = str(analysis)
    assert "SQuAD" not in analysis_str
    assert "ImageNet" not in analysis_str
    assert "CUAD" not in analysis_str
    assert "LegalBench" not in analysis_str

    # 3. Grounded in actual title / keywords
    assert "Quantum" in analysis_str or "Portfolio" in analysis_str


def test_chat_service_citation_grounding():
    """Verify citations do not fabricate hardcoded pages or legal excerpts."""
    paper = Paper(
        id=101,
        title="Graph Neural Networks for Drug-Target Interaction",
        abstract="We present a relational graph network for predicting drug target bindings.",
        authors="Alice Smith, Bob Jones",
        journal="Journal of Bioinformatics",
        publication_year=2024,
        page_count=8,
        structured_content=None,
    )

    # 1. Query about methodology
    citations = chat_service._detect_source_citations(paper, "What is the proposed model?", "")
    assert len(citations) > 0
    # Must not contain hardcoded page numbers for non-abstract sections without verified page maps
    for cit in citations:
        assert cit["page"] is None or cit["page"] == 1
        assert "Legal" not in cit["excerpt"]
        assert "statutory" not in cit["excerpt"].lower()

    # 2. Query about experiments
    citations_exp = chat_service._detect_source_citations(paper, "What were the results in section 4?", "")
    assert len(citations_exp) > 0
    assert citations_exp[0]["page"] is None  # Not hardcoded to 4!
    assert "baseline models" not in citations_exp[0]["excerpt"] or "Graph" in citations_exp[0]["excerpt"]


def test_chat_service_fallback_domain_agnosticism():
    """Verify chat fallback does not produce legal bench responses for biomedical/CS papers."""
    paper = Paper(
        id=102,
        title="Deep Reinforcement Learning for Autonomous Drone Navigation",
        abstract="Autonomous flight in dense forest canopies requires agile trajectory planning.",
        authors="John Doe",
        journal="Robotics and Autonomous Systems",
        publication_year=2025,
        page_count=12,
        structured_content=None,
    )

    resp = chat_service._generate_fallback_response("Explain this paper", paper)

    # Check fallback declaration
    assert "offline heuristic mode" in resp.lower()
    # Check absence of canned legal domain hallucinations
    assert "contract review" not in resp.lower()
    assert "statutory" not in resp.lower()
    assert "cuad" not in resp.lower()
    assert "legalbench" not in resp.lower()
    assert "Drone" in resp or "Autonomous" in resp


def test_comparison_metric_extraction_not_fabricated():
    """Verify comparison service returns 'Not reported' instead of hardcoding 88.5%."""
    results_without_metrics = "The model was trained using Adam optimizer with batch size 32."
    eval_metrics = []

    display, val = comparison_service._extract_metric_score("accuracy", results_without_metrics, eval_metrics)
    assert val is None
    assert "Not reported" in display

    # When accuracy is genuinely reported:
    results_with_acc = "Our model achieved 93.4% accuracy on the test partition."
    display_acc, val_acc = comparison_service._extract_metric_score("accuracy", results_with_acc, eval_metrics)
    assert val_acc == 93.4
    assert display_acc == "93.4%"

    # Guard against confusing dropout or unrelated percentages with accuracy
    results_with_dropout = "We used dropout 0.5 and 50% data split for cross-validation."
    display_drop, val_drop = comparison_service._extract_metric_score("accuracy", results_with_dropout, eval_metrics)
    assert val_drop is None
    assert "Not reported" in display_drop


def test_fallback_confidence_score_is_none():
    """Verify fallback synthesizer sets confidence_score to None to prevent false probability claims."""
    analysis = generate_heuristic_ai_analysis("Sample Paper", "Sample Abstract", "Sample")
    assert analysis["confidence_score"] is None
    assert "confidence_note" in analysis

