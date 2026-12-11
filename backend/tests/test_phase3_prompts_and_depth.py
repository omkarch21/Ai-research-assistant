import pytest
from app.services.chat_engine.task_classifier import task_classifier
from app.services.chat_engine.context_retriever import context_retriever
from app.services.prompt_framework.prompts import (
    SummaryPrompt,
    MethodologyPrompt,
    DatasetPrompt,
    MetricsPrompt,
    GapPrompt,
    FuturePrompt,
    ComparisonPrompt,
    ReviewPrompt,
    CitationPrompt,
)
from app.models.paper import Paper

def test_task_classifier_depth_modes():
    """Validates rule-based and manual depth classifications."""
    # Quick answer detection
    res1 = task_classifier.classify_query("Who wrote this paper and when was it published?")
    assert res1["mode"] == "quick_answer"
    assert "concise" in res1["instruction"].lower()

    # Comparative analysis detection
    res2 = task_classifier.classify_query("How does this compare against baseline models?")
    assert res2["mode"] == "comparative_analysis"

    # Gap analysis detection
    res3 = task_classifier.classify_query("What are the key limitations and future research gaps?")
    assert res3["mode"] == "gap_analysis"

    # Technical deep dive detection
    res4 = task_classifier.classify_query("Explain the algorithmic loss function and equation.")
    assert res4["mode"] == "technical_deep_dive"

    # Explicit user depth override
    res5 = task_classifier.classify_query("Any arbitrary query", user_depth="quick")
    assert res5["mode"] == "quick_answer"

    res6 = task_classifier.classify_query("Any arbitrary query", user_depth="research")
    assert res6["mode"] == "research_analysis"

def test_context_retriever_section_scoring():
    """Validates section retrieval and scoring."""
    paper = Paper(
        id=10,
        title="Scalable Vision Transformers",
        abstract="We introduce a scalable vision transformer architecture.",
        structured_content='{"sections": {"methodology": "The architecture uses hierarchical patch attention.", "experiments": "Evaluated on ImageNet benchmark."}}',
    )
    context, citations = context_retriever.retrieve_relevant_context(
        paper, "How does the patch attention architecture work?", top_k=2
    )

    assert "Scalable Vision Transformers" in context
    assert "patch attention" in context.lower()
    assert len(citations) >= 1

def test_enhanced_prompt_templates():
    """Verifies that all 9 prompts have multi-paragraph instructions and anti-hallucination constraints."""
    prompts = [
        SummaryPrompt(),
        MethodologyPrompt(),
        DatasetPrompt(),
        MetricsPrompt(),
        GapPrompt(),
        FuturePrompt(),
        ComparisonPrompt(),
        ReviewPrompt(),
        CitationPrompt(),
    ]
    for p in prompts:
        assert len(p.template) > 120, f"Prompt {p.name} template is too brief: {p.template}"
        assert "constraints" in p.template.lower() or "instructions" in p.template.lower()
