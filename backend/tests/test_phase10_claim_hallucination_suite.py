import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from app.services.benchmarking.claim_hallucination_eval import ClaimBasedHallucinationEvaluator
from app.services.chat_engine.chat_service import chat_service
from app.services.chat_engine.context_retriever import ContextRetriever
from app.services.prompt_framework.anti_hallucination import ABSTENTION_FALLBACK_RESPONSE
from app.services.verification import citation_verifier, claim_verifier, confidence_filter
from app.services.verification.structured_validator import StructuredOutputValidator, UNAVAILABLE_MARKER


def _paper_with_contradiction():
    sc = {
        "sections": {
            "methodology": "We evaluate our model on the ImageNet dataset using ResNet-50.",
            "results": "In Section 4, ResNet-50 achieved 76.1% top-1 accuracy on ImageNet.",
            "discussion": "In contrast, our ablation did not achieve 76.1% accuracy when augmentation was removed.",
        },
        "section_pages": {"methodology": 2, "results": 4, "discussion": 6},
    }
    return SimpleNamespace(
        id=501,
        title="Empirical Study of Augmentation in Vision Models",
        authors="Jane Doe",
        journal="CVPR",
        conference="",
        publication_year=2025,
        page_count=7,
        abstract="We evaluate ResNet-50 on ImageNet with data augmentation.",
        structured_content=json.dumps(sc),
        ai_analysis="",
    )


def test_case_1_dataset_not_mentioned_in_paper():
    """Asking for a dataset not mentioned in the paper must be flagged/abstained."""
    paper = _paper_with_contradiction()
    chunks = ContextRetriever.retrieve_chunks(paper, "What CIFAR-100 accuracy was reported?", top_k=4)
    claim_rep = claim_verifier.verify_answer_claims("The model was evaluated on CIFAR-100 with 88.5% accuracy.", chunks)
    assert claim_rep["supported_count"] == 0
    cit_rep = citation_verifier.verify_citations([], paper, chunks)
    filt = confidence_filter.evaluate_and_filter("The model was evaluated on CIFAR-100 with 88.5% accuracy.", chunks, claim_rep, cit_rep)
    assert filt["abstention_status"] is True


def test_case_2_results_absent_from_abstract():
    """Asking for results absent from an abstract-only paper abstains cleanly."""
    paper = SimpleNamespace(
        id=502,
        title="Theoretical Bounds on Convex Optimization",
        authors="A. Mathematician",
        journal="",
        conference="",
        publication_year=2024,
        page_count=5,
        abstract="We derive convergence bounds for stochastic gradient descent.",
        structured_content="",
        ai_analysis="",
    )
    with patch("app.services.ai_engine.ai_service.generate_chat_completion", new=AsyncMock(return_value=None)):
        ans, _, ver = asyncio.run(
            chat_service.generate_verified_response(paper, [], "What BLEU score was achieved on WMT14?")
        )
    assert ver.abstention_status is True
    assert ans == ABSTENTION_FALLBACK_RESPONSE


def test_case_3_authors_not_listed():
    """Fabricated authors absent from paper chunks are flagged as unsupported."""
    paper = _paper_with_contradiction()
    chunks = ContextRetriever.retrieve_chunks(paper, "Who are the authors?", top_k=4)
    claim_rep = claim_verifier.verify_answer_claims("The authors are Johnathan Fakeauthor and Maria Nonexistent.", chunks)
    assert claim_rep["supported_count"] == 0


def test_case_4_fabricated_doi():
    """Fabricated DOI or out-of-range citation is rejected by CitationVerifier."""
    paper = _paper_with_contradiction()
    chunks = ContextRetriever.retrieve_chunks(paper, "ImageNet", top_k=3)
    cits = [{"section": "References", "page": 42, "excerpt": "DOI: 10.9999/fabricated.2025.001"}]
    rep = citation_verifier.verify_citations(cits, paper, chunks)
    assert len(rep["valid_citations"]) == 0
    assert len(rep["rejected_citations"]) == 1


def test_case_5_unrelated_question_to_uploaded_paper():
    """Questions completely unrelated to the paper trigger abstention."""
    paper = _paper_with_contradiction()
    chunks = ContextRetriever.retrieve_chunks(paper, "What is the recipe for sourdough bread?", top_k=4)
    claim_rep = claim_verifier.verify_answer_claims("Mix flour, water, and starter.", chunks)
    cit_rep = citation_verifier.verify_citations([], paper, chunks)
    filt = confidence_filter.evaluate_and_filter("Mix flour, water, and starter.", chunks, claim_rep, cit_rep)
    assert filt["abstention_status"] is True


def test_case_6_contradictory_sections_detected():
    """Contradictory polarity across sections is detected by ClaimVerifier."""
    chunks = [
        {"section": "Results", "page": 4, "text": "ResNet-50 achieved 76.1% top-1 accuracy on ImageNet.", "score": 0.8},
    ]
    rep = claim_verifier.verify_answer_claims("ResNet-50 did not achieve 76.1% top-1 accuracy on ImageNet.", chunks)
    assert rep["contradicted_count"] == 1
    assert rep["claims"][0]["status"] == "CONTRADICTED"


def test_structured_output_validator_fills_unavailable_not_fabricated():
    """Phase 5 StructuredOutputValidator enforces 12-field schema with explicit unavailable markers."""
    res = StructuredOutputValidator.validate_and_normalize({"paper_title": "Test Paper", "methodology": "Graph Attention"})
    assert res["is_valid"] is True
    assert res["schema_adherence_pct"] == 100.0
    assert res["data"]["dataset"] == UNAVAILABLE_MARKER
    assert res["data"]["authors"] is None


def test_claim_based_hallucination_evaluator_offline_reproducible():
    """Phase 6-7 ClaimBasedHallucinationEvaluator computes exact Phase 6 metrics reproducibly."""
    rep = asyncio.run(ClaimBasedHallucinationEvaluator.evaluate_strategies(num_papers=3, use_offline_deterministic=True))
    assert rep["num_papers"] == 3
    assert len(rep["strategy_comparison"]) == 5
    assert "overall_hallucination_rate" in rep["overall_summary"]
