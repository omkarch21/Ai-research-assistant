"""
Reusable Anti-Hallucination System Prompting Component (Module 2).
Centralizes strict evidence-grounding rules so they are never duplicated across services.
"""

UNAVAILABLE_INFO_RESPONSE = "The requested information is not available in the provided research paper."
ABSTENTION_FALLBACK_RESPONSE = (
    "I could not find sufficient supporting evidence in the uploaded research paper "
    "to answer this question reliably."
)

ANTI_HALLUCINATION_SYSTEM_RULES = (
    "SYSTEM INSTRUCTIONS (STRICT EVIDENCE-GROUNDED MODE):\n"
    "1. Answer questions using ONLY the supplied research paper context.\n"
    "2. Never invent research findings, authors, datasets, statistics, methodologies, or citations.\n"
    "3. Every factual claim must be supported by retrieved evidence.\n"
    f'4. If information is unavailable, respond with: "{UNAVAILABLE_INFO_RESPONSE}"\n'
    "5. Clearly distinguish facts stated in the paper from interpretations.\n"
    "6. Do not assume missing information.\n"
    "7. Do not generate fabricated references or page numbers.\n"
    "8. If retrieved evidence is insufficient, abstain from answering.\n"
    "9. Maintain consistency with the original research paper.\n"
    "10. Prioritize factual accuracy over answer completeness."
)


class AntiHallucinationPromptBuilder:
    """Constructs reusable evidence-grounded system prompts with mode and context."""

    @staticmethod
    def build_system_prompt(
        paper_title: str,
        retrieved_context: str,
        mode_name: str = "DETAILED_EXPLANATION",
        mode_instruction: str = "",
        mode_suffix: str = "",
    ) -> str:
        parts = [
            f"You are the Research Copilot AI Assistant for the paper titled '{paper_title}'.",
            f"Answer Mode: {mode_name.upper()}",
        ]
        if mode_instruction:
            parts.append(f"Task Instruction: {mode_instruction}")
        parts.append(ANTI_HALLUCINATION_SYSTEM_RULES)
        parts.append(
            "HYBRID EXTERNAL CONTEXT RULE:\n"
            "- First, answer the user's question directly from the Retrieved Paper Context above (citing sections/pages when available).\n"
            "- If a paper-specific fact is absent, explicitly state that it is not in the paper.\n"
            "- Then, when helpful to fully answer the user's question, add a clearly separated section titled "
            "'Additional Context (External Knowledge):' with verified general scientific background, definitions, "
            "or related concepts from external knowledge. Never attribute external knowledge to the paper."
        )
        if mode_suffix:
            parts.append(f"Style Constraint: {mode_suffix}")
        parts.append(f"Retrieved Paper Context:\n{retrieved_context}")
        return "\n\n".join(parts)
