from typing import Any, Dict, List
from app.services.benchmarking.baselines import PromptingBaselines
from app.services.benchmarking.dataset import BenchmarkDatasetRepository
from app.services.benchmarking.scoring_engine import AutomatedScoringEngine


class AblationRunner:
    """Executes programmatic ablation studies isolating chaining and schema normalization contributions."""

    @staticmethod
    async def run_ablation_study(num_papers: int = 20) -> Dict[str, Any]:
        corpus = BenchmarkDatasetRepository.get_100_papers_corpus()[: max(1, min(num_papers, 100))]

        variants = [
            ("Full Proposed Framework", PromptingBaselines.run_proposed_structured_framework),
            ("w/o Prompt Chaining (Single Prompt)", PromptingBaselines.run_ablation_single_prompt),
            ("w/o Canonical Schema Mapping", PromptingBaselines.run_ablation_no_schema_mapping),
        ]

        summary: List[Dict[str, Any]] = []
        for variant_name, fn in variants:
            scores_list = []
            for paper in corpus:
                title = paper["title"]
                abstract = paper.get("abstract") or paper.get("summary") or ""
                out = await fn(title, abstract)
                sc = AutomatedScoringEngine.compute_all_scores(out, paper, variant_name)
                scores_list.append(sc)

            n = len(scores_list)
            summary.append({
                "variant": variant_name,
                "papers_evaluated": n,
                "accuracy_score": round(sum(s["accuracy_score"] for s in scores_list) / n, 2),
                "schema_adherence_score": round(sum(s["schema_adherence_score"] for s in scores_list) / n, 2),
                "structural_reliability_score": round(sum(s["structural_reliability_score"] for s in scores_list) / n, 2),
                "f1_score": round(sum(s["f1_score"] for s in scores_list) / n, 4),
                "rouge_l": round(sum(s["rouge_l"] for s in scores_list) / n, 4),
                "hallucination_rate": round(sum(s["hallucination_rate"] for s in scores_list) / n, 2),
                "execution_time_ms": round(sum(s["execution_time_ms"] for s in scores_list) / n, 2),
            })

        return {
            "num_papers": len(corpus),
            "variants": summary,
        }


class ErrorAnalyzer:
    """Extracts qualitative error taxonomy and concrete failure/success case studies from real runs."""

    @staticmethod
    async def analyze_corpus_errors(num_papers: int = 20) -> Dict[str, Any]:
        corpus = BenchmarkDatasetRepository.get_100_papers_corpus()[: max(1, min(num_papers, 100))]
        cases: List[Dict[str, Any]] = []

        taxonomy = {
            "missing_schema_fields": 0,
            "elevated_hallucination_gt_30pct": 0,
            "low_f1_lt_0_25": 0,
        }

        for paper in corpus:
            title = paper["title"]
            abstract = paper.get("abstract") or paper.get("summary") or ""

            zs_out = await PromptingBaselines.run_zero_shot(title, abstract)
            prop_out = await PromptingBaselines.run_proposed_structured_framework(title, abstract)

            zs_sc = AutomatedScoringEngine.compute_all_scores(zs_out, paper, "Zero-Shot")
            prop_sc = AutomatedScoringEngine.compute_all_scores(prop_out, paper, "Proposed")

            if prop_sc["schema_adherence_score"] < 100.0:
                taxonomy["missing_schema_fields"] += 1
            if prop_sc["hallucination_rate"] > 30.0:
                taxonomy["elevated_hallucination_gt_30pct"] += 1
            if prop_sc["f1_score"] < 0.25:
                taxonomy["low_f1_lt_0_25"] += 1

            cases.append({
                "paper_id": paper["paper_id"],
                "title": title,
                "domain": paper["domain"],
                "zero_shot_accuracy": zs_sc["accuracy_score"],
                "proposed_accuracy": prop_sc["accuracy_score"],
                "zero_shot_schema_adherence": zs_sc["schema_adherence_score"],
                "proposed_schema_adherence": prop_sc["schema_adherence_score"],
                "proposed_f1": prop_sc["f1_score"],
                "proposed_hallucination_rate": prop_sc["hallucination_rate"],
                "accuracy_gain": round(prop_sc["accuracy_score"] - zs_sc["accuracy_score"], 2),
            })

        # Sort to highlight largest gains and worst proposed failure cases
        by_gain = sorted(cases, key=lambda c: c["accuracy_gain"], reverse=True)
        by_halluc = sorted(cases, key=lambda c: c["proposed_hallucination_rate"], reverse=True)

        return {
            "num_papers_analyzed": len(corpus),
            "error_taxonomy": taxonomy,
            "top_improvement_cases": by_gain[:3],
            "challenging_failure_cases": by_halluc[:3],
        }


class HumanEvaluationEngine:
    """Provides unfabricated human evaluation annotation sheets and exact Cohen's kappa calculation."""

    @staticmethod
    def generate_annotation_sheet(num_papers: int = 20) -> Dict[str, Any]:
        corpus = BenchmarkDatasetRepository.get_100_papers_corpus()[: max(1, min(num_papers, 100))]
        items = [
            {
                "paper_id": p["paper_id"],
                "title": p["title"],
                "domain": p["domain"],
                "abstract_excerpt": (p.get("abstract") or "")[:300],
                "rubric": {
                    "factual_grounding_1_to_5": None,
                    "completeness_1_to_5": None,
                    "citation_accuracy_1_to_5": None,
                    "annotator_notes": "",
                },
            }
            for p in corpus
        ]
        return {
            "protocol": "Blinded 2-Annotator Scientific Quality Evaluation (Likert 1-5)",
            "total_items": len(items),
            "items": items,
        }

    @staticmethod
    def compute_inter_annotator_agreement(
        ratings_a: List[int], ratings_b: List[int]
    ) -> Dict[str, Any]:
        """Computes exact Cohen's kappa and raw agreement between two human annotators."""
        if not ratings_a or len(ratings_a) != len(ratings_b):
            raise ValueError("ratings_a and ratings_b must be non-empty lists of equal length.")

        n = len(ratings_a)
        labels = sorted(set(ratings_a) | set(ratings_b))

        observed_agree = sum(1 for a, b in zip(ratings_a, ratings_b) if a == b) / n

        expected_agree = 0.0
        for lbl in labels:
            p_a = sum(1 for a in ratings_a if a == lbl) / n
            p_b = sum(1 for b in ratings_b if b == lbl) / n
            expected_agree += p_a * p_b

        if expected_agree >= 1.0:
            kappa = 1.0 if observed_agree == 1.0 else 0.0
        else:
            kappa = (observed_agree - expected_agree) / (1.0 - expected_agree)

        return {
            "num_items": n,
            "observed_agreement": round(observed_agree, 4),
            "expected_agreement": round(expected_agree, 4),
            "cohens_kappa": round(kappa, 4),
            "mean_rating_annotator_a": round(sum(ratings_a) / n, 3),
            "mean_rating_annotator_b": round(sum(ratings_b) / n, 3),
        }
