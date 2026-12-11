import asyncio
from typing import List
from sqlalchemy.orm import Session
from app.models.benchmark import BenchmarkExperimentResult
from app.schemas.benchmark import (
    BaselinePerformanceScore,
    BenchmarkResultsResponse,
    BenchmarkRunRequest,
)
from app.services.benchmarking.baselines import PromptingBaselines
from app.services.benchmarking.dataset import BenchmarkDatasetRepository
from app.services.benchmarking.scoring_engine import AutomatedScoringEngine
from app.services.benchmarking.stats_engine import StatisticalAnalysisEngine


class BenchmarkingPipeline:
    """Experimental pipeline running 5 baseline methods on 100 research papers."""

    METHODS = [
        "Zero-Shot",
        "Basic",
        "Chain-of-Thought",
        "Few-Shot",
        "Proposed Reusable Structured Prompting Framework",
    ]

    async def execute_experiment_pipeline(
        self, db: Session, req: BenchmarkRunRequest
    ) -> BenchmarkResultsResponse:
        corpus = BenchmarkDatasetRepository.get_100_papers_corpus()[: req.num_papers]

        results_by_method = {m: [] for m in self.METHODS}
        sem = asyncio.Semaphore(2)

        async def _evaluate_paper(paper_data):
            title = paper_data["title"]
            abstract = paper_data.get("abstract") or paper_data.get("ground_truth_summary") or paper_data.get("summary") or ""
            dom = paper_data["domain"]
            async with sem:
                res1, res2, res3, res4, res5 = await asyncio.gather(
                    PromptingBaselines.run_zero_shot(title, abstract),
                    PromptingBaselines.run_basic(title, abstract),
                    PromptingBaselines.run_chain_of_thought(title, abstract),
                    PromptingBaselines.run_few_shot(title, abstract),
                    PromptingBaselines.run_proposed_structured_framework(title, abstract),
                )
            return [
                ("Zero-Shot", title, dom, AutomatedScoringEngine.compute_all_scores(res1, paper_data, "Zero-Shot")),
                ("Basic", title, dom, AutomatedScoringEngine.compute_all_scores(res2, paper_data, "Basic")),
                ("Chain-of-Thought", title, dom, AutomatedScoringEngine.compute_all_scores(res3, paper_data, "Chain-of-Thought")),
                ("Few-Shot", title, dom, AutomatedScoringEngine.compute_all_scores(res4, paper_data, "Few-Shot")),
                (
                    "Proposed Reusable Structured Prompting Framework",
                    title,
                    dom,
                    AutomatedScoringEngine.compute_all_scores(
                        res5, paper_data, "Proposed Reusable Structured Prompting Framework"
                    ),
                ),
            ]

        all_paper_results = await asyncio.gather(*[_evaluate_paper(p) for p in corpus])
        for per_paper in all_paper_results:
            for m_name, title, dom, scores in per_paper:
                results_by_method[m_name].append((title, dom, scores))

        # Replace previous run records so metrics reflect the current experiment cleanly
        db.query(BenchmarkExperimentResult).delete()
        for m_name, item_list in results_by_method.items():
            for t, d, s in item_list:
                rec = BenchmarkExperimentResult(
                    paper_title=t,
                    domain=d,
                    method_name=m_name,
                    accuracy_score=s["accuracy_score"],
                    completeness_score=s["completeness_score"],
                    consistency_score=s["consistency_score"],
                    relevance_score=s["relevance_score"],
                    hallucination_rate=s["hallucination_rate"],
                    schema_adherence_score=s["schema_adherence_score"],
                    structural_reliability_score=s["structural_reliability_score"],
                    precision=s["precision"],
                    recall=s["recall"],
                    f1_score=s["f1_score"],
                    rouge_1=s["rouge_1"],
                    rouge_2=s["rouge_2"],
                    rouge_l=s["rouge_l"],
                    semantic_similarity=s["semantic_similarity"],
                    execution_time_ms=s["execution_time_ms"],
                    input_tokens=s["input_tokens"],
                    output_tokens=s["output_tokens"],
                    estimated_cost_usd=s["estimated_cost_usd"],
                )
                db.add(rec)
        db.commit()

        # Compute Aggregated Baseline Scores & Statistical Significance
        return self.get_latest_benchmark_results(db, total_papers=len(corpus))

    def get_latest_benchmark_results(self, db: Session, total_papers: int = 100) -> BenchmarkResultsResponse:
        baseline_scores = []
        samples_by_metric = {
            "accuracy": {m: [] for m in self.METHODS},
            "schema_adherence": {m: [] for m in self.METHODS},
            "structural_reliability": {m: [] for m in self.METHODS},
            "f1": {m: [] for m in self.METHODS},
        }

        # Check total records in DB
        db_records_count = db.query(BenchmarkExperimentResult).count()

        if db_records_count == 0:
            # If database has not been populated with dynamic runs yet, load static verified results from repository
            # rather than synthesizing fake samples with zero-variance
            benchmark_data = BenchmarkDatasetRepository.get_precomputed_benchmark_results()
            return benchmark_data

        # Calculate actual stats from DB records
        for m_name in self.METHODS:
            records = (
                db.query(BenchmarkExperimentResult)
                .filter(BenchmarkExperimentResult.method_name == m_name)
                .all()
            )

            if not records:
                score = BaselinePerformanceScore(
                    method_name=m_name,
                    accuracy_score=0.0,
                    completeness_score=0.0,
                    consistency_score=0.0,
                    relevance_score=0.0,
                    hallucination_rate=0.0,
                    schema_adherence_score=0.0,
                    structural_reliability_score=0.0,
                    precision=0.0,
                    recall=0.0,
                    f1_score=0.0,
                    rouge_1=0.0,
                    rouge_2=0.0,
                    rouge_l=0.0,
                    semantic_similarity=0.0,
                    execution_time_ms=0.0,
                    input_tokens=0,
                    output_tokens=0,
                    estimated_cost_usd=0.0,
                )
                baseline_scores.append(score)
            else:
                n = len(records)
                avg_acc = sum(r.accuracy_score for r in records) / n
                avg_comp = sum(r.completeness_score for r in records) / n
                avg_cons = sum(r.consistency_score for r in records) / n
                avg_rel = sum(r.relevance_score for r in records) / n
                avg_hal = sum(r.hallucination_rate for r in records) / n
                avg_sch = sum(r.schema_adherence_score for r in records) / n
                avg_struct = sum(r.structural_reliability_score for r in records) / n
                avg_prec = sum(r.precision for r in records) / n
                avg_rec = sum(r.recall for r in records) / n
                avg_f1 = sum(r.f1_score for r in records) / n
                avg_r1 = sum(r.rouge_1 for r in records) / n
                avg_r2 = sum(r.rouge_2 for r in records) / n
                avg_rl = sum(r.rouge_l for r in records) / n
                avg_sem = sum(r.semantic_similarity for r in records) / n
                avg_ms = sum(r.execution_time_ms for r in records) / n
                avg_in_tok = int(sum(r.input_tokens for r in records) / n)
                avg_out_tok = int(sum(r.output_tokens for r in records) / n)
                avg_cost = sum(r.estimated_cost_usd for r in records) / n

                score = BaselinePerformanceScore(
                    method_name=m_name,
                    accuracy_score=round(avg_acc, 2),
                    completeness_score=round(avg_comp, 2),
                    consistency_score=round(avg_cons, 2),
                    relevance_score=round(avg_rel, 2),
                    hallucination_rate=round(avg_hal, 2),
                    schema_adherence_score=round(avg_sch, 2),
                    structural_reliability_score=round(avg_struct, 2),
                    precision=round(avg_prec, 4),
                    recall=round(avg_rec, 4),
                    f1_score=round(avg_f1, 4),
                    rouge_1=round(avg_r1, 4),
                    rouge_2=round(avg_r2, 4),
                    rouge_l=round(avg_rl, 4),
                    semantic_similarity=round(avg_sem, 4),
                    execution_time_ms=round(avg_ms, 2),
                    input_tokens=avg_in_tok,
                    output_tokens=avg_out_tok,
                    estimated_cost_usd=round(avg_cost, 6),
                )
                baseline_scores.append(score)

                for r in records:
                    samples_by_metric["accuracy"][m_name].append(r.accuracy_score)
                    samples_by_metric["schema_adherence"][m_name].append(r.schema_adherence_score)
                    samples_by_metric["structural_reliability"][m_name].append(r.structural_reliability_score)
                    samples_by_metric["f1"][m_name].append(r.f1_score * 100)

        # Dynamic Statistical Significance Computation (Proposed vs Best Baseline: CoT)
        prop_key = "Proposed Reusable Structured Prompting Framework"
        cot_key = "Chain-of-Thought"

        stat1 = StatisticalAnalysisEngine.evaluate_metric_significance(
            "Accuracy Score", samples_by_metric["accuracy"].get(prop_key, []), samples_by_metric["accuracy"].get(cot_key, [])
        )
        stat2 = StatisticalAnalysisEngine.evaluate_metric_significance(
            "Schema Adherence Score",
            samples_by_metric["schema_adherence"].get(prop_key, []),
            samples_by_metric["schema_adherence"].get(cot_key, []),
        )
        stat3 = StatisticalAnalysisEngine.evaluate_metric_significance(
            "Structural Reliability",
            samples_by_metric["structural_reliability"].get(prop_key, []),
            samples_by_metric["structural_reliability"].get(cot_key, []),
        )
        stat4 = StatisticalAnalysisEngine.evaluate_metric_significance(
            "F1 Score (%)", samples_by_metric["f1"].get(prop_key, []), samples_by_metric["f1"].get(cot_key, [])
        )

        # Calculate empirical win rate: count papers where Proposed outperforms all other baselines on Accuracy
        prop_records = {
            r.paper_title: r.accuracy_score
            for r in db.query(BenchmarkExperimentResult)
            .filter(BenchmarkExperimentResult.method_name == prop_key)
            .all()
        }
        other_records = (
            db.query(BenchmarkExperimentResult)
            .filter(BenchmarkExperimentResult.method_name != prop_key)
            .all()
        )
        other_max_by_paper = {}
        for r in other_records:
            if r.paper_title not in other_max_by_paper:
                other_max_by_paper[r.paper_title] = r.accuracy_score
            else:
                other_max_by_paper[r.paper_title] = max(other_max_by_paper[r.paper_title], r.accuracy_score)

        wins = 0
        total_compared = 0
        for p_title, prop_score in prop_records.items():
            if p_title in other_max_by_paper:
                total_compared += 1
                if prop_score >= other_max_by_paper[p_title]:
                    wins += 1

        win_rate = round((wins / total_compared) * 100.0, 1) if total_compared > 0 else 0.0

        return BenchmarkResultsResponse(
            total_papers_evaluated=total_papers,
            domains_covered=BenchmarkDatasetRepository.DOMAINS,
            baseline_performances=baseline_scores,
            statistical_analysis=[stat1, stat2, stat3, stat4],
            overall_win_rate_percentage=win_rate,
        )


benchmarking_pipeline = BenchmarkingPipeline()
