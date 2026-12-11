import re
from typing import Dict, Any


class TaskClassifier:
    """Classifies user queries into specific answer modes to determine prompt behavior and token budget."""

    MODES = {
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

    MODE_CONFIGS: Dict[str, Dict[str, Any]] = {
        "quick_answer": {
            "mode": "quick_answer",
            "instruction": "Answer concisely, directly, and factually in 2-4 sentences without conversational preamble.",
            "target_tokens": 200,
            "system_suffix": "Provide a quick, concise, factual response. Avoid unnecessary filler.",
        },
        "detailed_explanation": {
            "mode": "detailed_explanation",
            "instruction": "Provide a thorough, comprehensive explanation with structural markdown headers, clear bullet points, and section evidence.",
            "target_tokens": 700,
            "system_suffix": "Provide a well-structured, detailed explanation grounding all claims in the paper.",
        },
        "research_analysis": {
            "mode": "research_analysis",
            "instruction": "Deliver an in-depth academic critique analyzing scientific methodology, empirical evaluation rigor, statistical significance, and literature implications.",
            "target_tokens": 1000,
            "system_suffix": "Adopt a senior peer reviewer persona. Scrutinize methodology, dataset integrity, and research validity.",
        },
        "comparative_analysis": {
            "mode": "comparative_analysis",
            "instruction": "Compare and contrast methodological choices, performance trade-offs, advantages, and limitations relative to standard baselines.",
            "target_tokens": 800,
            "system_suffix": "Focus on comparative trade-offs, baseline differentiations, and empirical benchmarking.",
        },
        "gap_analysis": {
            "mode": "gap_analysis",
            "instruction": "Synthesize unaddressed challenges, experimental blind spots, unvalidated assumptions, and high-impact future research avenues.",
            "target_tokens": 750,
            "system_suffix": "Identify unresolved questions, failure modes, and fertile research directions.",
        },
        "technical_deep_dive": {
            "mode": "technical_deep_dive",
            "instruction": "Deconstruct algorithmic formulations, architectural mechanics, loss functions, parameter complexities, and mathematical designs.",
            "target_tokens": 900,
            "system_suffix": "Focus on algorithmic specifics, mathematical definitions, and technical architectural details.",
        },
    }

    @classmethod
    def classify_query(cls, query: str, user_depth: str = "auto") -> Dict[str, Any]:
        """
        Classifies query into appropriate answer mode.
        If user explicitly provides depth ('quick', 'detailed', etc.), uses that mode.
        Otherwise applies robust rule-based pattern matching.
        """
        depth_clean = (user_depth or "auto").strip().lower()
        if depth_clean in cls.MODES:
            mode_key = cls.MODES[depth_clean]
            return cls.MODE_CONFIGS[mode_key]

        q_lower = query.strip().lower()

        # 1. Comparative Analysis
        if any(term in q_lower for term in ["compare", "comparison", "differ from", "versus", "vs", "better than", "baseline", "alternative"]):
            return cls.MODE_CONFIGS["comparative_analysis"]

        # 2. Gap Analysis
        if any(term in q_lower for term in ["gap", "limitation", "weakness", "future work", "missing", "future research", "shortcoming", "unresolved", "blind spot"]):
            return cls.MODE_CONFIGS["gap_analysis"]

        # 3. Technical Deep Dive
        if any(term in q_lower for term in ["algorithm", "equation", "loss function", "architecture", "mathematical", "layer", "hyperparameter", "complexity", "pseudocode", "formula"]):
            return cls.MODE_CONFIGS["technical_deep_dive"]

        # 4. Research Analysis
        if any(term in q_lower for term in ["critique", "evaluate", "analyze", "rigor", "threats to validity", "empirical validity", "peer review", "statistical significance"]):
            return cls.MODE_CONFIGS["research_analysis"]

        # 5. Quick Answer: Short factual or metadata queries
        if re.search(r"^(what|who|when|where)\s+(is|are|was|were|published|authors?|year|venue|doi|name)\b", q_lower) or \
           any(phrase in q_lower for phrase in ["who wrote", "what year", "publication date", "what conference", "which journal", "briefly", "short answer", "in one sentence"]):
            return cls.MODE_CONFIGS["quick_answer"]

        # 6. Detailed Explanation (Default for descriptive/explanatory queries)
        return cls.MODE_CONFIGS["detailed_explanation"]


task_classifier = TaskClassifier()
