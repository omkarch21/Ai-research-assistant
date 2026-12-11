import re
from typing import Any, Dict, List


def _extract_sentences(text: str) -> List[str]:
    """Splits text into meaningful sentences."""
    if not text:
        return []
    sentences = re.split(r"(?<=[.!?])\s+", text.strip())
    return [s.strip() for s in sentences if len(s.strip()) > 15]


def _extract_key_phrases(text: str) -> List[str]:
    """Finds key candidate technical phrases from text."""
    if not text:
        return []
    # Capture capitalized terms or technical words
    matches = re.findall(r"\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b", text)
    # Deduplicate while preserving order
    seen = set()
    phrases = []
    for m in matches:
        m_lower = m.lower()
        if m_lower not in seen and len(m) > 3 and m_lower not in {"this", "that", "these", "those", "abstract", "paper"}:
            seen.add(m_lower)
            phrases.append(m)
    return phrases


def generate_heuristic_ai_analysis(
    title: str, abstract: str, keywords: str, method_name: str = "Proposed"
) -> Dict[str, Any]:
    """
    Generates method-specific analysis outputs for each prompting strategy.
    Grounds answers in the actual title, abstract, and keywords rather than inventing
    unsupported domain benchmarks (like SQuAD or ImageNet) or unverified metrics.
    All outputs include clear fallback provenance flags.
    """
    clean_abstract = (abstract or "").strip()
    sentences = _extract_sentences(clean_abstract)
    extracted_phrases = _extract_key_phrases(clean_abstract or title)
    kw_list = [k.strip() for k in (keywords or "").split(",") if k.strip()]

    # Grounded summary components
    if sentences:
        first_sentence = sentences[0]
        summary_core = " ".join(sentences[:2]) if len(sentences) >= 2 else sentences[0]
    else:
        first_sentence = f"The study '{title}' addresses technical methodology and experimental evaluation."
        summary_core = f"The paper '{title}' investigates computational approaches and scientific methodology."

    # Grounded problem
    problem_statement = (
        sentences[1] if len(sentences) > 1 and any(w in sentences[1].lower() for w in ["problem", "challenge", "bottleneck", "issue", "limit"])
        else f"Investigating key research questions and technical challenges outlined in '{title}'."
    )

    # Heuristic fallback notice
    fallback_note = "[Offline Fallback: Derived from paper metadata and abstract text]"

    if method_name == "Zero-Shot":
        # Zero-Shot: Minimal unguided output (missing many schema fields)
        return {
            "is_fallback": True,
            "fallback_notice": fallback_note,
            "executive_summary": f"Zero-shot summary of '{title}': {first_sentence}",
            "research_problem": problem_statement,
            "methodology": f"Methodological formulation based on: {', '.join(kw_list) if kw_list else title}.",
        }

    elif method_name == "Basic":
        # Basic Prompting: Standard 5-field response
        return {
            "is_fallback": True,
            "fallback_notice": fallback_note,
            "executive_summary": f"Basic extraction for '{title}': {summary_core}",
            "research_problem": problem_statement,
            "objectives": [
                f"Analyze core questions in {title}",
                "Evaluate experimental performance against baseline standards",
            ],
            "methodology": f"Empirical framework incorporating {', '.join(extracted_phrases[:3]) if extracted_phrases else 'described methods'}.",
            "results": sentences[-1] if len(sentences) >= 3 else "Findings as detailed in the publication text.",
        }

    elif method_name == "Chain-of-Thought":
        # Chain-of-Thought: Step-by-step reasoning structure grounded in paper text
        reasoning = [
            f"Step 1: Examined problem statement from abstract: {first_sentence[:120]}...",
            f"Step 2: Identified candidate methods: {', '.join(extracted_phrases[:3]) if extracted_phrases else title}.",
            f"Step 3: Reviewed reported evaluation scope and experimental findings.",
            f"Step 4: Synthesized research context and limitations from documented text.",
        ]
        return {
            "is_fallback": True,
            "fallback_notice": fallback_note,
            "executive_summary": f"Step-by-step CoT Analysis of '{title}': {summary_core}",
            "reasoning_chain": reasoning,
            "research_problem": problem_statement,
            "objectives": [
                f"Step 1: Formalize research problem addressed in '{title}'",
                "Step 2: Validate experimental outcomes across reported test settings",
            ],
            "methodology": f"Multi-step procedure involving {', '.join(extracted_phrases[:2]) if extracted_phrases else 'algorithmic evaluation'}.",
            "dataset_analysis": "Evaluated on datasets/experiments documented in the paper.",
            "evaluation_metrics": ["Metrics reported in paper text"],
            "results": sentences[-1] if len(sentences) >= 2 else "Results as detailed in the publication text.",
            "limitations": ["Inference based on abstract extraction without live LLM verification."],
        }

    elif method_name == "Few-Shot":
        # Few-Shot: Exemplar guided response
        return {
            "is_fallback": True,
            "fallback_notice": fallback_note,
            "executive_summary": f"Few-shot exemplar guided extraction for '{title}': {summary_core}",
            "research_problem": f"Task: Extract key problem in '{title}' -> {problem_statement}",
            "objectives": [
                f"Target 1: Architecture ({', '.join(extracted_phrases[:2]) if extracted_phrases else 'Algorithm'})",
                "Target 2: Empirical validation",
            ],
            "methodology": f"Exemplar-guided extraction of methodology for: {title}.",
            "dataset_analysis": "Target datasets extracted from study context.",
            "algorithms_used": extracted_phrases[:3] if extracted_phrases else ["Methodology described in paper"],
            "evaluation_metrics": ["Paper-specific metrics"],
            "results": sentences[-1] if len(sentences) >= 3 else "Empirical outcomes reported in publication.",
            "limitations": ["Sensitive to exemplar prompt alignment; generated in offline fallback mode."],
        }

    else:
        # Proposed Reusable Structured Prompting Framework: Complete 17-field schema grounded in actual text
        algo_candidates = extracted_phrases[:4] if extracted_phrases else [f"{title} Algorithm", "Optimization / Analytical Model"]
        primary_kws = kw_list if kw_list else (extracted_phrases[:3] if extracted_phrases else ["Scientific Computing", "Methodology"])

        return {
            "is_fallback": True,
            "fallback_notice": fallback_note,
            "executive_summary": f"Literature analysis of '{title}'. {summary_core}",
            "research_problem": problem_statement,
            "objectives": [
                f"Formulate and analyze core methods in '{title}'.",
                "Conduct systematic experimental validation on reported benchmarks.",
                "Assess empirical performance and methodological trade-offs.",
            ],
            "methodology": f"The study investigates {clean_abstract[:250]}..." if clean_abstract else f"Empirical evaluation and system formulation proposed in '{title}'.",
            "dataset_analysis": f"Datasets and experimental splits as described in the publication '{title}'.",
            "algorithms_used": algo_candidates,
            "evaluation_metrics": [
                "Empirical metrics specified by paper authors",
                "Comparative benchmark performance",
            ],
            "results": sentences[-1] if len(sentences) >= 3 else f"Performance characteristics and findings as reported in '{title}'.",
            "advantages": [
                f"Directly targets challenges in {title}.",
                "Structured approach documented in the research paper.",
            ],
            "limitations": [
                "Full live LLM analysis unavailable; synthesized via offline abstract heuristic.",
                "Detailed mathematical derivations should be verified directly against the PDF text.",
            ],
            "research_gap": f"Addressing unresolved questions in {title} as outlined by the authors.",
            "future_scope": f"Further extensions of {title} methodology to related domain applications.",
            "applications": [
                f"Research and development in {primary_kws[0] if primary_kws else 'this domain'}",
                "Automated Scientific Literature Analysis",
            ],
            "novel_contributions": [
                f"Contributions to {', '.join(primary_kws[:2])} as described in the paper.",
                f"Empirical and architectural insights from '{title}'.",
            ],
            "difficulty_level": "Intermediate",
            "research_category": primary_kws[0] if primary_kws else "Scientific Literature",
            "confidence_score": None,  # Explicitly None to prevent misleading calibrated probability display
            "confidence_note": "Uncalibrated offline heuristic; live model inference confidence score unavailable.",
        }

