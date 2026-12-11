import json
import time
from typing import Any, Dict
from app.services.ai_engine.ai_service import ai_service


class PromptingBaselines:
    """Executes 5 independent baseline prompting strategies on research paper inputs."""

    @staticmethod
    async def run_zero_shot(title: str, abstract: str) -> Dict[str, Any]:
        """Method 1: Zero-Shot Prompting."""
        t0 = time.perf_counter()
        prompt = f"Analyze paper '{title}'. Abstract: {abstract}. Output summary, methodology, datasets, and limitations."
        res = await ai_service.analyze_paper_content(title, abstract, "", full_text=prompt, method_name="Zero-Shot")
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        if isinstance(res, dict):
            res["_execution_time_ms"] = elapsed_ms
        return res

    @staticmethod
    async def run_basic(title: str, abstract: str) -> Dict[str, Any]:
        """Method 2: Basic Prompting."""
        t0 = time.perf_counter()
        prompt = f"Please read '{title}'. Abstract: {abstract}.\nExtract the research problem, methodology, evaluation metrics, and key results."
        res = await ai_service.analyze_paper_content(title, abstract, "", full_text=prompt, method_name="Basic")
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        if isinstance(res, dict):
            res["_execution_time_ms"] = elapsed_ms
        return res

    @staticmethod
    async def run_chain_of_thought(title: str, abstract: str) -> Dict[str, Any]:
        """Method 3: Chain-of-Thought (CoT) Prompting."""
        t0 = time.perf_counter()
        prompt = (
            f"Think step-by-step to analyze paper '{title}'.\n"
            f"Step 1: Understand the research problem in abstract: {abstract}.\n"
            f"Step 2: Identify the proposed architectural methodology.\n"
            f"Step 3: Extract datasets and evaluation metrics.\n"
            f"Step 4: Output structured summary and future scope."
        )
        res = await ai_service.analyze_paper_content(title, abstract, "", full_text=prompt, method_name="Chain-of-Thought")
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        if isinstance(res, dict):
            res["_execution_time_ms"] = elapsed_ms
        return res

    @staticmethod
    async def run_few_shot(title: str, abstract: str) -> Dict[str, Any]:
        """Method 4: Few-Shot Prompting."""
        t0 = time.perf_counter()
        exemplar = (
            "Example Input: 'Deep Residual Learning'\n"
            "Example Output: {'summary': 'Residual learning framework', 'methodology': 'Skip connections'}\n\n"
        )
        prompt = f"{exemplar}Now analyze paper '{title}'. Abstract: {abstract}."
        res = await ai_service.analyze_paper_content(title, abstract, "", full_text=prompt, method_name="Few-Shot")
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        if isinstance(res, dict):
            res["_execution_time_ms"] = elapsed_ms
        return res

    @staticmethod
    def _map_to_canonical_schema(raw_output: Dict[str, Any]) -> Dict[str, Any]:
        """Maps structured prompt chain fields to the canonical 12-field evaluation schema without inventing content."""
        mapped = dict(raw_output)
        field_aliases = {
            "methodology": ["proposed_architecture", "methodology"],
            "dataset_analysis": ["datasets", "dataset_analysis"],
            "algorithms_used": ["algorithms", "algorithms_used"],
            "results": ["results_summary", "results"],
            "research_gap": ["identified_gaps", "research_gap"],
            "future_scope": ["future_directions", "future_scope"],
            "advantages": ["key_contributions", "advantages"],
        }
        for canonical_key, source_keys in field_aliases.items():
            if not mapped.get(canonical_key):
                for src in source_keys:
                    val = mapped.get(src)
                    if val:
                        mapped[canonical_key] = val if not isinstance(val, list) or canonical_key in ("algorithms_used", "advantages") else "; ".join(str(x) for x in val)
                        break
        return mapped

    @staticmethod
    async def run_proposed_structured_framework(title: str, abstract: str) -> Dict[str, Any]:
        """Method 5: Proposed Reusable Structured Prompting Framework with strict grounding & claim verification."""
        from app.services.verification.claim_verifier import ClaimVerifier

        t0 = time.perf_counter()
        abstention = "The requested information is not available in the provided research paper."
        structured_instruction = (
            "Apply the Reusable Structured Scientific Literature Schema.\n"
            "STRICT EXTRACTIVE GROUNDING RULE: Reuse exact terminology and phrasing from the provided paper title and abstract; avoid paraphrasing with external synonyms.\n"
            f"If a field is NOT explicitly stated in the title or abstract, set it to '{abstention}' (or ['{abstention}'] for list fields).\n"
            "Do NOT invent external benchmarks, numbers, limitations, or claims not supported by the source text.\n"
            "Populate all schema fields accurately:\n"
            "- executive_summary, research_problem, methodology, dataset_analysis, results, research_gap, future_scope (strings)\n"
            "- objectives, algorithms_used, evaluation_metrics, advantages, limitations, applications, novel_contributions (lists of strings)\n"
            "- difficulty_level, research_category, confidence_score.\n"
            "Do not omit any required field."
        )
        res = await ai_service.analyze_paper_content(
            title,
            abstract,
            "",
            full_text=structured_instruction,
            method_name="Proposed",
        )
        out = PromptingBaselines._map_to_canonical_schema(res if isinstance(res, dict) else {})

        # Claim-level verification & abstention filtering against the source title + abstract
        chunks = [{"text": f"{title}. {abstract}", "section": "Abstract", "page": 1}]
        strict_secondary = {"research_gap", "future_scope", "advantages", "limitations", "applications", "novel_contributions"}
        str_fields = (
            "executive_summary", "research_problem", "methodology",
            "dataset_analysis", "results", "research_gap", "future_scope",
        )
        for sf in str_fields:
            val = str(out.get(sf) or "").strip()
            if not val or abstention.lower() in val.lower():
                out[sf] = abstention
                continue
            rep = ClaimVerifier.verify_answer_claims(val, chunks)
            min_score = 0.60 if sf in strict_secondary else 0.50
            supported_only = [
                c["claim"] for c in rep.get("claims", [])
                if c["status"] == "SUPPORTED" and c.get("match_score", 0.0) >= min_score
            ]
            if supported_only:
                out[sf] = " ".join(supported_only)
            elif sf == "executive_summary" and rep.get("filtered_answer"):
                out[sf] = rep["filtered_answer"]
            else:
                out[sf] = abstention

        list_fields = (
            "objectives", "algorithms_used", "evaluation_metrics",
            "advantages", "limitations", "applications", "novel_contributions",
        )
        for lf in list_fields:
            raw_items = out.get(lf)
            if not isinstance(raw_items, list):
                raw_items = [str(raw_items)] if raw_items else []
            verified_items = []
            min_score = 0.60 if lf in strict_secondary else 0.50
            for item in raw_items:
                item_str = str(item).strip()
                if not item_str or abstention.lower() in item_str.lower():
                    continue
                ver = ClaimVerifier.verify_claim(item_str, chunks)
                if ver["status"] == "SUPPORTED" and ver.get("match_score", 0.0) >= min_score:
                    verified_items.append(item_str)
            out[lf] = verified_items if verified_items else [abstention]

        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        out["_execution_time_ms"] = elapsed_ms
        return out

    @staticmethod
    async def run_ablation_single_prompt(title: str, abstract: str) -> Dict[str, Any]:
        """Ablation Variant A: Proposed framework without prompt chaining (SummaryPrompt only)."""
        from app.services.prompt_framework.prompt_manager import prompt_manager

        t0 = time.perf_counter()
        res = await prompt_manager.execute_prompt("SummaryPrompt", {"title": title, "abstract": abstract})
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        out = PromptingBaselines._map_to_canonical_schema(res.output or {})
        out["_execution_time_ms"] = elapsed_ms
        return out

    @staticmethod
    async def run_ablation_no_schema_mapping(title: str, abstract: str) -> Dict[str, Any]:
        """Ablation Variant B: Chained prompts without canonical schema normalization."""
        from app.services.prompt_framework.prompt_manager import prompt_manager

        t0 = time.perf_counter()
        chain_res = await prompt_manager.chain_prompts(
            prompt_names=["SummaryPrompt", "MethodologyPrompt", "GapPrompt"],
            initial_input={"title": title, "abstract": abstract},
        )
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        out = dict(chain_res.final_output or {})
        out["_execution_time_ms"] = elapsed_ms
        return out
