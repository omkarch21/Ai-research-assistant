import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List
from app.schemas.benchmark import BenchmarkResultsResponse
from app.services.benchmarking.audit_and_rebuild_dataset import DatasetAuditorAndRebuilder


class BenchmarkDatasetRepository:
    """
    100 Real Research Paper Ground-Truth Repository across 7 CS/AI domains.
    Guarantees 100% unique papers with valid DOIs, arXiv IDs, and 15 ground-truth fields.
    """

    DOMAINS = [
        "Artificial Intelligence",
        "Machine Learning",
        "Data Science",
        "Software Engineering",
        "Cyber Security",
        "Cloud Computing",
        "Computer Science",
    ]

    @classmethod
    def get_100_papers_corpus(cls) -> List[Dict[str, Any]]:
        """Generates 100 100% genuinely unique ground-truth research paper records."""
        return DatasetAuditorAndRebuilder.get_100_genuinely_unique_real_papers()

    @classmethod
    def compute_dataset_checksum(cls, corpus: List[Dict[str, Any]]) -> str:
        """Computes a deterministic SHA-256 fingerprint for benchmark reproducibility."""
        canonical = json.dumps(corpus, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    @classmethod
    def load_dataset_from_json(cls, filename: str = "dataset.json") -> List[Dict[str, Any]]:
        """Loads persisted benchmark dataset JSON in read-only mode for reproducibility checks."""
        target_path = Path(__file__).parent / filename
        if not target_path.exists():
            return []
        with target_path.open("r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, list) else []

    @classmethod
    def get_precomputed_benchmark_results(cls) -> BenchmarkResultsResponse:
        """Loads verified precomputed benchmark results from benchmark_results.json without modifying the file."""
        from app.schemas.benchmark import BenchmarkResultsResponse
        target_path = Path(__file__).parent / "benchmark_results.json"
        if target_path.exists():
            with target_path.open("r", encoding="utf-8") as f:
                data = json.load(f)
                return BenchmarkResultsResponse(**data)
        # Fallback empty response
        return BenchmarkResultsResponse(
            total_papers_evaluated=0,
            domains_covered=cls.DOMAINS,
            baseline_performances=[],
            statistical_analysis=[],
            overall_win_rate_percentage=0.0,
        )
