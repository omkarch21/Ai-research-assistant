from typing import Any, List
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.api.v1.endpoints.users import get_current_user
from app.models.user import User
from app.schemas.benchmark import (
    BenchmarkResultsResponse,
    BenchmarkRunRequest,
    IEEEPaperResponse,
)
from app.services.benchmarking.claim_hallucination_eval import ClaimBasedHallucinationEvaluator
from app.services.benchmarking.dataset import BenchmarkDatasetRepository
from app.services.benchmarking.dataset_validator import DatasetValidator
from app.services.benchmarking.hallucination_eval import HallucinationBenchmarkRunner
from app.services.benchmarking.pipeline import benchmarking_pipeline
from app.services.benchmarking.paper_generator import IEEEPaperGenerator
from app.services.benchmarking.publication_suite import (
    AblationRunner,
    ErrorAnalyzer,
    HumanEvaluationEngine,
)


class CohenKappaRequest(BaseModel):
    ratings_a: List[int] = Field(..., min_length=1)
    ratings_b: List[int] = Field(..., min_length=1)

router = APIRouter()


@router.post("/run", response_model=BenchmarkResultsResponse)
async def run_benchmark_pipeline(
    req: BenchmarkRunRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Executes the benchmark evaluation pipeline across the 100-paper corpus."""
    try:
        return await benchmarking_pipeline.execute_experiment_pipeline(db, req)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Benchmark execution failed: {str(e)}")


@router.get("/results", response_model=BenchmarkResultsResponse)
def get_benchmark_results(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Retrieves latest aggregated benchmark scores, dynamic p-values, and statistical metrics."""
    return benchmarking_pipeline.get_latest_benchmark_results(db)


@router.get("/ieee-paper", response_model=IEEEPaperResponse)
def get_ieee_paper_manuscript(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Generates a publication-ready IEEE conference paper manuscript and LaTeX tables."""
    results = benchmarking_pipeline.get_latest_benchmark_results(db)
    return IEEEPaperGenerator.generate_ieee_manuscript(results)


@router.post("/export")
def export_benchmark_data(
    format_type: str = "json",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Streams benchmark results as a downloadable CSV or JSON file."""
    results = benchmarking_pipeline.get_latest_benchmark_results(db)

    if format_type.lower() == "csv":
        csv_content = "Method,Accuracy,SchemaAdherence,StructuralReliability,F1,ROUGE_L,HallucinationRate,LatencyMs\n"
        for b in results.baseline_performances:
            csv_content += (
                f'"{b.method_name}",{b.accuracy_score},{b.schema_adherence_score},'
                f"{b.structural_reliability_score},{b.f1_score},{b.rouge_l},"
                f"{b.hallucination_rate},{b.execution_time_ms}\n"
            )
        return Response(
            content=csv_content,
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=benchmark_results.csv"},
        )

    return Response(
        content=results.model_dump_json(indent=2),
        media_type="application/json",
        headers={"Content-Disposition": "attachment; filename=benchmark_results.json"},
    )


@router.get("/dataset-validation")
def validate_benchmark_dataset(
    current_user: User = Depends(get_current_user),
) -> Any:
    """Validates the 100-paper benchmark corpus and verifies dataset.json reproducibility checksum."""
    corpus = BenchmarkDatasetRepository.get_100_papers_corpus()
    report = DatasetValidator.validate_dataset(corpus)
    persisted = BenchmarkDatasetRepository.load_dataset_from_json("dataset.json")
    persisted_checksum = (
        BenchmarkDatasetRepository.compute_dataset_checksum(persisted) if persisted else None
    )
    report["dataset_json_present"] = len(persisted) > 0
    report["dataset_json_matches"] = persisted_checksum == report["dataset_checksum"]
    return report


@router.post("/claim-hallucination-eval")
async def run_claim_hallucination_evaluation(
    num_papers: int = Query(20, ge=1, le=100),
    offline_deterministic: bool = Query(False),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Runs Phase 6-7 claim-level hallucination evaluation across all 5 prompting strategies."""
    return await ClaimBasedHallucinationEvaluator.evaluate_strategies(
        num_papers=num_papers,
        use_offline_deterministic=offline_deterministic,
    )


@router.post("/ablation-study")
async def run_ablation_study(
    num_papers: int = Query(20, ge=5, le=100),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Runs an ablation study comparing Full Proposed Framework vs. single-prompt and unmapped variants."""
    return await AblationRunner.run_ablation_study(num_papers=num_papers)


@router.get("/error-analysis")
async def get_qualitative_error_analysis(
    num_papers: int = Query(20, ge=5, le=100),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Extracts qualitative error taxonomy and concrete failure/success case studies."""
    return await ErrorAnalyzer.analyze_corpus_errors(num_papers=num_papers)


@router.get("/human-eval/template")
def get_human_evaluation_template(
    num_papers: int = Query(20, ge=5, le=100),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Generates a blinded human evaluation annotation sheet without fabricated ratings."""
    return HumanEvaluationEngine.generate_annotation_sheet(num_papers=num_papers)


@router.post("/human-eval/cohen-kappa")
def compute_human_eval_kappa(
    payload: CohenKappaRequest,
    current_user: User = Depends(get_current_user),
) -> Any:
    """Computes exact Cohen's kappa inter-annotator agreement from two human annotators' ratings."""
    try:
        return HumanEvaluationEngine.compute_inter_annotator_agreement(
            payload.ratings_a, payload.ratings_b
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/hallucination-eval")
async def run_7way_hallucination_benchmark(
    num_papers: int = Query(10, ge=1, le=100),
    format_type: str = Query("json"),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Runs the 7-way hallucination reduction benchmark comparing RAG + Claim Verification against baselines."""
    report = await HallucinationBenchmarkRunner.run_7way_evaluation(num_papers=num_papers)
    if format_type.lower() == "csv":
        csv_lines = [
            "Method,Accuracy,HallucinationRate,Faithfulness,CitationAccuracy,EvidenceCoverage,SchemaAdherence,AbstentionAccuracy,LatencyMs"
        ]
        for m in report["methods"]:
            csv_lines.append(
                f'"{m["method_name"]}",{m["accuracy_score"]},{m["hallucination_rate"]},'
                f'{m["faithfulness"]},{m["citation_accuracy"]},{m["evidence_coverage"]},'
                f'{m["schema_adherence_score"]},{m["abstention_accuracy"]},{m["execution_time_ms"]}'
            )
        return Response(
            content="\n".join(csv_lines),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=hallucination_7way_results.csv"},
        )
    return report
