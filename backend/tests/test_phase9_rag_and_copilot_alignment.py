import asyncio
from app.services.ai_engine.ai_service import AIService
from app.services.chat_engine.task_classifier import TaskClassifier


def test_task_classifier_supports_all_frontend_and_legacy_depth_modes():
    """Verify TaskClassifier honors all DepthSelector UI modes as well as legacy mode keys."""
    expected = {
        "quick": "quick_answer",
        "standard": "detailed_explanation",
        "detailed": "detailed_explanation",
        "deep": "research_analysis",
        "research": "research_analysis",
        "methodology": "technical_deep_dive",
        "technical": "technical_deep_dive",
        "experimental": "comparative_analysis",
        "comparative": "comparative_analysis",
        "critique": "gap_analysis",
        "gap": "gap_analysis",
    }
    for depth_key, expected_mode in expected.items():
        cfg = TaskClassifier.classify_query("Explain this paper", user_depth=depth_key)
        assert cfg["mode"] == expected_mode


def test_ai_service_chat_completion_graceful_when_unconfigured():
    """Verify AIService.generate_chat_completion returns None cleanly when no client is configured."""
    svc = AIService()
    svc.client = None
    result = asyncio.run(svc.generate_chat_completion([{"role": "user", "content": "Hello"}]))
    assert result is None
