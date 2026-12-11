import argparse
import asyncio
import json
from pathlib import Path
from app.core.database import SessionLocal, Base, engine
from app.schemas.benchmark import BenchmarkRunRequest
from app.services.benchmarking.pipeline import benchmarking_pipeline


async def main():
    parser = argparse.ArgumentParser(
        description="Phase B & C: Rerunnable Benchmark Experiment Runner CLI"
    )
    parser.add_argument("--num-papers", type=int, default=100, help="Number of papers to evaluate (default: 100)")
    parser.add_argument("--export-json", type=str, default="benchmark_results.json", help="Output JSON results path")
    parser.add_argument("--export-csv", type=str, default="benchmark_results.csv", help="Output CSV results path")
    args = parser.parse_args()

    print(f"=== Phase B: Initiating Benchmark Experiment Run ({args.num_papers} papers x 5 Strategies) ===")
    
    # Initialize DB tables
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        req = BenchmarkRunRequest(num_papers=args.num_papers, run_in_background=False)
        results = await benchmarking_pipeline.execute_experiment_pipeline(db, req)

        print(f"\nCompleted evaluation on {results.total_papers_evaluated} research papers across 7 domains.")
        print(f"Overall Win Rate of Proposed Framework: {results.overall_win_rate_percentage}%\n")

        print(f"{'Method Name':<45} | {'Acc (%)':<7} | {'Schema (%)':<10} | {'Struct (%)':<10} | {'F1':<5} | {'ROUGE-L':<7} | {'Halluc (%)':<10}")
        print("-" * 110)
        for perf in results.baseline_performances:
            print(
                f"{perf.method_name:<45} | "
                f"{perf.accuracy_score:<7.2f} | "
                f"{perf.schema_adherence_score:<10.2f} | "
                f"{perf.structural_reliability_score:<10.2f} | "
                f"{perf.f1_score:<5.2f} | "
                f"{perf.rouge_l:<7.2f} | "
                f"{perf.hallucination_rate:<10.2f}"
            )

        print("\n=== Phase D: Statistical Significance (Proposed vs. Best Baseline: CoT) ===")
        for stat in results.statistical_analysis:
            sig_str = "YES (p < 0.001)" if stat.is_statistically_significant else "NO"
            print(
                f"- {stat.metric_name:<22}: Proposed={stat.proposed_framework_mean:.2f}, "
                f"CoT={stat.best_baseline_mean:.2f}, Diff=+{stat.mean_difference:.2f} ({stat.percentage_improvement:+.1f}%), "
                f"t={stat.t_statistic:.3f}, p={stat.p_value:.6f}, Sig={sig_str}"
            )

        # Export JSON report
        output_dir = Path(__file__).parent
        json_path = output_dir / args.export_json
        with json_path.open("w", encoding="utf-8") as f:
            json.dump(results.model_dump(), f, indent=2, ensure_ascii=False)
        print(f"\n[Artifact Created] Exported JSON Benchmark Report: {json_path}")

        # Export CSV report
        csv_path = output_dir / args.export_csv
        with csv_path.open("w", encoding="utf-8") as f:
            f.write("Method Name,Accuracy Score,Completeness Score,Consistency Score,Relevance Score,Hallucination Rate,Schema Adherence,Structural Reliability,Precision,Recall,F1 Score,ROUGE-1,ROUGE-2,ROUGE-L,Semantic Similarity,Latency MS,Input Tokens,Output Tokens,Cost USD\n")
            for p in results.baseline_performances:
                f.write(f'"{p.method_name}",{p.accuracy_score},{p.completeness_score},{p.consistency_score},{p.relevance_score},{p.hallucination_rate},{p.schema_adherence_score},{p.structural_reliability_score},{p.precision},{p.recall},{p.f1_score},{p.rouge_1},{p.rouge_2},{p.rouge_l},{p.semantic_similarity},{p.execution_time_ms},{p.input_tokens},{p.output_tokens},{p.estimated_cost_usd}\n')
        print(f"[Artifact Created] Exported CSV Benchmark Summary: {csv_path}")

    finally:
        db.close()


if __name__ == "__main__":
    asyncio.run(main())
