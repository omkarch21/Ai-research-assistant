import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from app.schemas.chat import VerifiedAnswerPayload
from app.services.benchmarking.hallucination_eval import HallucinationBenchmarkRunner
from app.services.chat_engine.chat_service import chat_service
from app.services.chat_engine.context_retriever import ContextRetriever
from app.services.chat_engine.vector_store import DocumentChunk, PaperVectorStore
from app.services.pdf_engine.engine import IntelligentPDFEngine
from app.services.prompt_framework.anti_hallucination import (
    ABSTENTION_FALLBACK_RESPONSE,
    ANTI_HALLUCINATION_SYSTEM_RULES,
)
from app.services.verification import citation_verifier, claim_verifier, confidence_filter


def _make_sample_paper():
    sc = {
        "sections": {
            "methodology": "We train a Graph Attention Network (GAT) using AdamW optimizer on citation graphs.",
            "dataset": "All experiments are conducted on the Cora and PubMed citation benchmark datasets.",
            "results": "Our GAT model achieves 84.2% classification accuracy on Cora.",
        },
        "section_pages": {
            "methodology": 3,
            "dataset": 4,
            "results": 5,
        },
    }
    return SimpleNamespace(
        id=101,
        title="Graph Attention Networks for Citation Analysis",
        authors="Alice Smith, Bob Lee",
        journal="NeurIPS",
        conference="",
        publication_year=2025,
        page_count=8,
        abstract="We propose a Graph Attention Network evaluated on Cora and PubMed datasets.",
        structured_content=json.dumps(sc),
        ai_analysis="",
    )


def test_1_correctly_answering_with_available_evidence():
    """1. Correctly answers questions when supporting evidence is present."""
    paper = _make_sample_paper()
    chunks = ContextRetriever.retrieve_chunks(paper, "What dataset was used?", top_k=4)
    assert len(chunks) > 0

    raw = "The experiments were conducted on the Cora and PubMed citation benchmark datasets."
    claim_rep = claim_verifier.verify_answer_claims(raw, chunks)
    assert claim_rep["supported_count"] == 1
    assert claim_rep["claims"][0]["status"] == "SUPPORTED"

    cit_rep = citation_verifier.verify_citations(
        [{"section": "Dataset", "page": 4, "excerpt": chunks[0]["text"][:100]}],
        paper,
        chunks,
    )
    filt = confidence_filter.evaluate_and_filter(raw, chunks, claim_rep, cit_rep)
    assert filt["abstention_status"] is False
    assert filt["verification_status"] == "SUPPORTED"


def test_2_refusing_when_evidence_is_missing():
    """2. Abstains cleanly when no relevant evidence exists in the paper."""
    paper = SimpleNamespace(
        id=102,
        title="Quantum Error Correction",
        authors="",
        journal="",
        conference="",
        publication_year=2024,
        page_count=4,
        abstract="We study surface codes for quantum error correction.",
        structured_content="",
        ai_analysis="",
    )
    chunks = ContextRetriever.retrieve_chunks(paper, "What ImageNet top-5 accuracy was achieved?", top_k=3)
    claim_rep = claim_verifier.verify_answer_claims("The model achieved 98.1% ImageNet top-5 accuracy.", chunks)
    cit_rep = citation_verifier.verify_citations([], paper, chunks)
    filt = confidence_filter.evaluate_and_filter("The model achieved 98.1% ImageNet top-5 accuracy.", chunks, claim_rep, cit_rep)
    assert filt["abstention_status"] is True
    assert filt["final_answer"] == ABSTENTION_FALLBACK_RESPONSE


def test_3_detecting_fabricated_datasets():
    """3. Detects fabricated dataset names not present in retrieved chunks."""
    paper = _make_sample_paper()
    chunks = ContextRetriever.retrieve_chunks(paper, "What dataset was used?", top_k=4)
    rep = claim_verifier.verify_answer_claims("The researchers evaluated on the FakeBench99 dataset.", chunks)
    assert rep["claims"][0]["status"] in ("UNSUPPORTED", "PARTIALLY_SUPPORTED")
    assert rep["supported_count"] == 0


def test_4_detecting_incorrect_research_findings():
    """4. Detects contradicted numeric findings against retrieved evidence."""
    paper = _make_sample_paper()
    chunks = ContextRetriever.retrieve_chunks(paper, "What accuracy did GAT achieve on Cora?", top_k=4)
    rep = claim_verifier.verify_answer_claims("Our GAT model achieves 99.9% classification accuracy on Cora.", chunks)
    assert rep["claims"][0]["status"] == "CONTRADICTED"
    assert rep["contradicted_count"] == 1


def test_5_detecting_fabricated_citations():
    """5. Rejects citations with out-of-bounds page numbers or fabricated excerpts."""
    paper = _make_sample_paper()  # page_count = 8
    chunks = ContextRetriever.retrieve_chunks(paper, "dataset", top_k=3)
    cits = [
        {"section": "Results", "page": 99, "excerpt": "Our GAT model achieves 84.2% classification accuracy on Cora."},
        {"section": "Fake Section", "page": 2, "excerpt": "Completely fabricated quote about Mars rovers and propulsion."},
    ]
    cit_rep = citation_verifier.verify_citations(cits, paper, chunks)
    assert len(cit_rep["valid_citations"]) == 0
    assert len(cit_rep["rejected_citations"]) == 2


def test_6_handling_contradictory_evidence():
    """6. Rejects answer via abstention when claims contradict retrieved evidence."""
    paper = _make_sample_paper()
    chunks = ContextRetriever.retrieve_chunks(paper, "What optimizer was used?", top_k=4)
    raw = "We did not use AdamW optimizer on citation graphs."
    claim_rep = claim_verifier.verify_answer_claims(raw, chunks)
    cit_rep = citation_verifier.verify_citations([], paper, chunks)
    filt = confidence_filter.evaluate_and_filter(raw, chunks, claim_rep, cit_rep)
    assert filt["abstention_status"] is True
    assert filt["verification_status"] == "CONTRADICTED"


def test_7_handling_irrelevant_chunks_and_cross_paper_isolation():
    """7. Ensures PaperVectorStore isolates chunks strictly to target paper_id and abstains on irrelevant chunks."""
    chunks = [
        DocumentChunk("c1", paper_id=1, section="Abstract", page=1, text="Transformer attention for machine translation."),
        DocumentChunk("c2", paper_id=2, section="Abstract", page=1, text="Crispr gene editing in mammalian cells."),
    ]
    res = PaperVectorStore.score_and_retrieve(chunks, query="Crispr gene editing", target_paper_id=1, top_k=3, min_score=0.08)
    assert len(res) == 0  # Paper 2's Crispr chunk must NEVER leak into Paper 1


def test_8_validating_structured_output_schema():
    """8. Validates VerifiedAnswerPayload Pydantic schema end-to-end."""
    payload = VerifiedAnswerPayload(
        question="What dataset was used?",
        generated_answer="Cora and PubMed were used.",
        claims=[],
        supporting_evidence=["All experiments are conducted on Cora and PubMed."],
        citation=[],
        verification_status="SUPPORTED",
        evidence_coverage=1.0,
        warnings=[],
        abstention_status=False,
    )
    assert payload.verification_status == "SUPPORTED"
    assert "1. Answer questions using ONLY" in ANTI_HALLUCINATION_SYSTEM_RULES


def test_9_handling_empty_or_corrupted_pdf_gracefully():
    """9. Handles empty/corrupted/missing PDFs without crashing and abstains cleanly in ChatService."""
    engine = IntelligentPDFEngine()
    parsed = engine.process_pdf("corrupted_missing_file.pdf")
    assert parsed["metadata"]["total_pages"] == 0

    empty_paper = SimpleNamespace(
        id=999,
        title="Empty Paper",
        authors="",
        journal="",
        conference="",
        publication_year=None,
        page_count=0,
        abstract="",
        structured_content="",
        ai_analysis="",
    )
    from app.services.ai_engine.ai_service import ai_service
    with patch.object(ai_service, "generate_chat_completion", new=AsyncMock(return_value=None)):
        ans, cits, ver = asyncio.run(
            chat_service.generate_verified_response(empty_paper, [], "What dataset was used?")
        )
    assert ver.abstention_status is True
    assert ans == ABSTENTION_FALLBACK_RESPONSE


def test_10_7way_hallucination_benchmark_runner():
    """10. Verifies 7-way HallucinationBenchmarkRunner produces all 7 strategies and metrics."""
    mock_out = {
        "executive_summary": "A structured summary.",
        "research_problem": "Core problem.",
        "objectives": ["Obj 1"],
        "methodology": "Proposed method.",
        "dataset_analysis": "Dataset details.",
        "algorithms_used": ["Algo 1"],
        "evaluation_metrics": ["Accuracy"],
        "results": "Results summary.",
        "advantages": ["Adv 1"],
        "limitations": ["Lim 1"],
        "research_gap": "Gap 1.",
        "future_scope": "Future 1.",
    }
    with patch("app.services.benchmarking.baselines.ai_service.analyze_paper_content", new=AsyncMock(return_value=mock_out)):
        report = asyncio.run(HallucinationBenchmarkRunner.run_7way_evaluation(num_papers=2))
    assert report["num_papers"] == 2
    assert len(report["methods"]) == 7
    names = [m["method_name"] for m in report["methods"]]
    assert "Proposed Framework + RAG" in names
    assert "Proposed Framework + RAG + Claim-Level Verification" in names
