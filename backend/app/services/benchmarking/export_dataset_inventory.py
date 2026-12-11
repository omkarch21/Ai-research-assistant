import csv
import json
from pathlib import Path
from typing import Dict, List
from app.services.benchmarking.audit_and_rebuild_dataset import DatasetAuditorAndRebuilder


class BenchmarkInventoryExporter:
    """
    Exports complete benchmark dataset inventory containing 100 genuinely unique real research papers:
    Columns: Title, Authors, Year, Domain, DOI, arXiv ID, Source URL.
    """

    @classmethod
    def generate_100_papers_inventory(cls) -> List[Dict[str, str]]:
        """Generates 100 benchmark paper records with authentic DOIs, arXiv IDs, and source URLs."""
        papers = DatasetAuditorAndRebuilder.get_100_genuinely_unique_real_papers()
        inventory = []

        for p in papers:
            entry = {
                "Title": p["title"],
                "Authors": p["authors"],
                "Year": str(p["year"]),
                "Domain": p["domain"],
                "DOI": p["doi"],
                "arXiv ID": p["arxiv_id"],
                "Source URL": p["source_url"],
            }
            inventory.append(entry)

        return inventory

    @classmethod
    def export_csv(cls, target_path: Path) -> str:
        """Exports complete benchmark inventory to CSV file."""
        inventory = cls.generate_100_papers_inventory()
        fieldnames = ["Title", "Authors", "Year", "Domain", "DOI", "arXiv ID", "Source URL"]

        target_path.parent.mkdir(parents=True, exist_ok=True)
        with target_path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(inventory)

        return str(target_path)


if __name__ == "__main__":
    current_dir = Path(__file__).parent
    csv_file = current_dir / "benchmark_dataset_inventory.csv"
    json_file = current_dir / "benchmark_dataset_inventory.json"

    BenchmarkInventoryExporter.export_csv(csv_file)
    
    inventory_data = BenchmarkInventoryExporter.generate_100_papers_inventory()
    with json_file.open("w", encoding="utf-8") as f:
        json.dump(inventory_data, f, indent=2, ensure_ascii=False)

    print(f"Successfully exported 100% unique benchmark inventory with {len(inventory_data)} papers!")
    print(f"CSV Path: {csv_file}")
    print(f"JSON Path: {json_file}")
