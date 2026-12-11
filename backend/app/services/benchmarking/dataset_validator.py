from typing import Any, Dict, List, Set
from app.services.benchmarking.dataset import BenchmarkDatasetRepository


class DatasetValidator:
    """Dataset Quality Check, Uniqueness, and Reproducibility Validation Engine."""

    REQUIRED_FIELDS = [
        "paper_id",
        "title",
        "authors",
        "year",
        "domain",
        "abstract",
        "summary",
        "problem_statement",
        "objectives",
        "methodology",
        "dataset_used",
        "evaluation_metrics",
        "results",
        "contributions",
        "limitations",
        "future_work",
    ]

    @classmethod
    def validate_dataset(cls, corpus: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Performs strict quality, uniqueness, schema, and reproducibility checks on the corpus."""
        total_papers = len(corpus)
        field_errors: List[str] = []
        null_count = 0
        domain_counts: Dict[str, int] = {}

        seen_ids: Set[Any] = set()
        seen_titles: Set[str] = set()
        seen_dois: Set[str] = set()
        duplicate_count = 0

        for idx, paper in enumerate(corpus):
            pid = paper.get("paper_id", idx + 1)
            domain = paper.get("domain", "Unknown")
            domain_counts[domain] = domain_counts.get(domain, 0) + 1

            # 1. Domain validity
            if domain not in BenchmarkDatasetRepository.DOMAINS:
                field_errors.append(f"Paper #{pid} has unrecognized domain '{domain}'")

            # 2. Uniqueness checks (paper_id, title, doi)
            if pid in seen_ids:
                duplicate_count += 1
                field_errors.append(f"Duplicate paper_id detected: {pid}")
            seen_ids.add(pid)

            norm_title = str(paper.get("title", "")).strip().lower()
            if norm_title:
                if norm_title in seen_titles:
                    duplicate_count += 1
                    field_errors.append(f"Paper #{pid} has duplicate title '{paper.get('title')}'")
                seen_titles.add(norm_title)

            doi = str(paper.get("doi", "")).strip().lower()
            if doi:
                if doi in seen_dois:
                    duplicate_count += 1
                    field_errors.append(f"Paper #{pid} has duplicate DOI '{doi}'")
                seen_dois.add(doi)

            # 3. Year sanity check
            year = paper.get("year")
            if not isinstance(year, int) or year < 1950 or year > 2030:
                field_errors.append(f"Paper #{pid} has invalid publication year '{year}'")

            # 4. Required fields presence and non-empty check (handles str and list)
            for req_field in cls.REQUIRED_FIELDS:
                if req_field not in paper:
                    field_errors.append(f"Paper #{pid} missing required field '{req_field}'")
                else:
                    val = paper[req_field]
                    is_empty_str = isinstance(val, str) and len(val.strip()) == 0
                    is_empty_list = isinstance(val, list) and (
                        len(val) == 0 or all(isinstance(x, str) and not x.strip() for x in val)
                    )
                    if val is None or is_empty_str or is_empty_list:
                        null_count += 1
                        field_errors.append(f"Paper #{pid} has empty/null value for field '{req_field}'")

        checksum = BenchmarkDatasetRepository.compute_dataset_checksum(corpus)
        is_valid = len(field_errors) == 0 and total_papers >= 100

        return {
            "total_papers": total_papers,
            "required_fields_count": len(cls.REQUIRED_FIELDS),
            "is_valid": is_valid,
            "null_or_empty_values": null_count,
            "duplicate_entries": duplicate_count,
            "total_errors": len(field_errors),
            "error_details": field_errors[:10],
            "domain_distribution": domain_counts,
            "dataset_checksum": checksum,
        }


if __name__ == "__main__":
    corpus = BenchmarkDatasetRepository.get_100_papers_corpus()
    val_report = DatasetValidator.validate_dataset(corpus)
    persisted = BenchmarkDatasetRepository.load_dataset_from_json("dataset.json")
    persisted_checksum = (
        BenchmarkDatasetRepository.compute_dataset_checksum(persisted) if persisted else None
    )

    print("=== Phase 7: Dataset Validation & Reproducibility Report ===")
    print(f"Total Papers: {val_report['total_papers']}")
    print(f"Dataset Valid: {val_report['is_valid']}")
    print(f"Null/Empty Values: {val_report['null_or_empty_values']}")
    print(f"Duplicate Entries: {val_report['duplicate_entries']}")
    print(f"SHA-256 Checksum: {val_report['dataset_checksum']}")
    print(f"dataset.json Match: {persisted_checksum == val_report['dataset_checksum']}")
    print("Domain Distribution:")
    for dom, count in val_report["domain_distribution"].items():
        print(f"  - {dom}: {count} papers")
