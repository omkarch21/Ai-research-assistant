"""
Context Window & Token Budget Management for C2/C3 Attribution (Phase 30).

Enforces explicit context limits for Quality Mode (C3) without silent truncation
or silent model substitution. Separates benchmark 4096-input configs from actual
Gemini model limits and never injects SciRIFF answer-length hints in production.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import math
from typing import Any, Dict, List, Optional


DEFAULT_ATTRIBUTION_MODEL = "gemini-3.5-flash-lite"
DEFAULT_MAX_OUTPUT_TOKENS = 1024
DEFAULT_SAFETY_MARGIN_TOKENS = 512

MODEL_CONTEXT_LIMITS: Dict[str, int] = {
    "gemini-3.5-flash-lite": 1048576,
    "gemini-2.5-flash-lite": 1048576,
    "gemini-2.5-flash": 1048576,
    "gemini-flash-lite-latest": 1048576,
    "gemini-flash-latest": 1048576,
    "gpt-4o-mini": 128000,
    "gpt-4o": 128000,
}


@dataclass(frozen=True)
class ContextBudgetReport:
    """Explicit token budget breakdown for full-context C3 eligibility."""

    model_id: str
    model_context_limit: int
    reserved_output_tokens: int
    safety_margin_tokens: int
    system_prompt_tokens: int
    question_tokens: int
    paragraph_framing_tokens: int
    document_text_tokens: int
    total_estimated_tokens: int
    available_input_budget: int
    fits_quality_mode: bool
    recommended_mode: str
    token_counting_method: str
    reason: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class ContextBudgetManager:
    """Computes deterministic input+output budgets for Quality Mode (C3)."""

    def __init__(
        self,
        model_id: str = DEFAULT_ATTRIBUTION_MODEL,
        max_context_tokens: Optional[int] = None,
        reserved_output_tokens: int = DEFAULT_MAX_OUTPUT_TOKENS,
        safety_margin_tokens: int = DEFAULT_SAFETY_MARGIN_TOKENS,
    ):
        self.model_id = model_id or DEFAULT_ATTRIBUTION_MODEL
        self.model_context_limit = (
            int(max_context_tokens)
            if max_context_tokens is not None
            else MODEL_CONTEXT_LIMITS.get(self.model_id, 128000)
        )
        self.reserved_output_tokens = int(reserved_output_tokens)
        self.safety_margin_tokens = int(safety_margin_tokens)

    @staticmethod
    def estimate_tokens(text: str) -> int:
        """
        Conservative deterministic token estimator for offline budgeting.
        Never makes external API calls.
        """
        if not text:
            return 0
        words = len(text.split())
        chars = len(text)
        return max(1, int(math.ceil(max(words * 1.35, chars / 4.0))))

    def evaluate_quality_budget(
        self,
        *,
        system_prompt: str,
        question: str,
        paper_title: str,
        paragraphs: List[Dict[str, Any]],
    ) -> ContextBudgetReport:
        sys_tokens = self.estimate_tokens(system_prompt)
        q_tokens = self.estimate_tokens(
            f"Paper Title: {paper_title}\nQuestion: {question}\n"
            f"Format JSON instruction and question repetition: {question}"
        )

        framing_tokens = 0
        doc_tokens = 0
        for p in paragraphs:
            pid = str(p.get("paragraph_id", "P0"))
            sec = str(p.get("section_title") or "Unknown")
            txt = str(p.get("original_text") or p.get("text") or "")
            framing_tokens += self.estimate_tokens(f"[{pid}] (Section: {sec})\n")
            doc_tokens += self.estimate_tokens(txt)

        total_input = sys_tokens + q_tokens + framing_tokens + doc_tokens
        total_estimated = total_input + self.reserved_output_tokens + self.safety_margin_tokens
        available_input_budget = max(
            0,
            self.model_context_limit - self.reserved_output_tokens - self.safety_margin_tokens,
        )
        fits = total_input <= available_input_budget

        if fits:
            reason = (
                f"Full paper fits Quality Mode budget ({total_input:,} estimated input tokens "
                f"<= {available_input_budget:,} available input tokens for {self.model_id})."
            )
            recommended = "quality"
        else:
            reason = (
                f"Paper exceeds Quality Mode input budget ({total_input:,} estimated input tokens "
                f"> {available_input_budget:,} available input tokens for {self.model_id}, "
                f"after reserving {self.reserved_output_tokens:,} output + {self.safety_margin_tokens:,} safety tokens). "
                "Please switch explicitly to Efficient Mode (C2 hybrid top-12 retrieval)."
            )
            recommended = "efficient"

        return ContextBudgetReport(
            model_id=self.model_id,
            model_context_limit=self.model_context_limit,
            reserved_output_tokens=self.reserved_output_tokens,
            safety_margin_tokens=self.safety_margin_tokens,
            system_prompt_tokens=sys_tokens,
            question_tokens=q_tokens,
            paragraph_framing_tokens=framing_tokens,
            document_text_tokens=doc_tokens,
            total_estimated_tokens=total_estimated,
            available_input_budget=available_input_budget,
            fits_quality_mode=fits,
            recommended_mode=recommended,
            token_counting_method="deterministic_char_word_upper_bound",
            reason=reason,
        )
