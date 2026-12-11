import copy
from app.services.benchmarking.dataset import BenchmarkDatasetRepository
from app.services.benchmarking.dataset_validator import DatasetValidator


def test_100_paper_corpus_passes_strict_validation_and_checksum():
    """Verify the 100-paper benchmark corpus passes all schema, uniqueness, and domain checks."""
    corpus = BenchmarkDatasetRepository.get_100_papers_corpus()
    report = DatasetValidator.validate_dataset(corpus)

    assert report["total_papers"] == 100
    assert report["is_valid"] is True
    assert report["null_or_empty_values"] == 0
    assert report["duplicate_entries"] == 0
    assert report["total_errors"] == 0
    assert len(report["domain_distribution"]) == 7
    assert len(report["dataset_checksum"]) == 64


def test_dataset_reproducibility_checksum_is_deterministic_and_matches_json():
    """Verify SHA-256 checksum is deterministic and matches persisted dataset.json."""
    corpus_a = BenchmarkDatasetRepository.get_100_papers_corpus()
    corpus_b = BenchmarkDatasetRepository.get_100_papers_corpus()
    checksum_a = BenchmarkDatasetRepository.compute_dataset_checksum(corpus_a)
    checksum_b = BenchmarkDatasetRepository.compute_dataset_checksum(corpus_b)

    assert checksum_a == checksum_b

    persisted = BenchmarkDatasetRepository.load_dataset_from_json("dataset.json")
    assert len(persisted) == 100
    assert BenchmarkDatasetRepository.compute_dataset_checksum(persisted) == checksum_a


def test_dataset_validator_catches_duplicates_empty_lists_and_invalid_year():
    """Verify DatasetValidator detects duplicate IDs/titles, empty list fields, and bad years."""
    corpus = copy.deepcopy(BenchmarkDatasetRepository.get_100_papers_corpus())
    # Inject a duplicate title, empty list, and invalid year
    corpus[1]["title"] = corpus[0]["title"]
    corpus[2]["objectives"] = []
    corpus[3]["year"] = 1800

    report = DatasetValidator.validate_dataset(corpus)
    assert report["is_valid"] is False
    assert report["duplicate_entries"] >= 1
    assert report["null_or_empty_values"] >= 1
    assert report["total_errors"] >= 3


def test_dataset_validation_endpoint(client, auth_headers):
    """Verify authenticated GET /api/v1/benchmarks/dataset-validation endpoint."""
    res = client.get("/api/v1/benchmarks/dataset-validation", headers=auth_headers)
    assert res.status_code == 200
    data = res.json()
    assert data["is_valid"] is True
    assert data["total_papers"] == 100
    assert data["dataset_json_present"] is True
    assert data["dataset_json_matches"] is True
