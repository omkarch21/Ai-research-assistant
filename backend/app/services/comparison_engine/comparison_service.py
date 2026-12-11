import csv
import io
import json
import re
from typing import Any, Dict, List, Optional, Tuple
from sqlalchemy.orm import Session
from app.models.paper import Paper
from app.schemas.comparison import (
    ComparisonMatrixResponse,
    MetricScores,
    PaperComparisonColumn,
)
from app.services.ai_engine.ai_service import ai_service


class ComparisonService:
    """Multi-paper comparison engine synthesizing 14 scientific dimensions and generating CSV export matrices."""

    DIMENSIONS = [
        "Research Problem",
        "Objectives",
        "Dataset",
        "Algorithm",
        "Model",
        "Accuracy",
        "Precision",
        "Recall",
        "F1 Score",
        "Advantages",
        "Limitations",
        "Future Work",
        "Research Gap",
        "Novel Contributions",
    ]

    async def generate_matrix(self, db: Session, user_id: int, paper_ids: List[int]) -> ComparisonMatrixResponse:
        papers = (
            db.query(Paper)
            .filter(Paper.id.in_(paper_ids), Paper.user_id == user_id)
            .all()
        )

        columns: List[PaperComparisonColumn] = []

        for p in papers:
            # 1. Inspect cached AI Analysis or run analysis
            if p.ai_analysis:
                try:
                    ai_data = json.loads(p.ai_analysis)
                except Exception:
                    ai_data = await ai_service.analyze_paper_content(p.title, p.abstract or "", p.keywords or "")
            else:
                ai_data = await ai_service.analyze_paper_content(p.title, p.abstract or "", p.keywords or "")

            # 2. Extract metrics
            eval_metrics = ai_data.get("evaluation_metrics", [])
            results_str = ai_data.get("results", "")
            # Also consider paper abstract text and methodology if results_str is brief
            combined_metric_sources = [results_str] + eval_metrics
            if p.abstract:
                combined_metric_sources.append(p.abstract)
            if ai_data.get("methodology"):
                combined_metric_sources.append(ai_data.get("methodology"))

            # Extract genuine numerical score metrics from text if reported
            acc_str, acc_val = self._extract_metric_score("accuracy", results_str, combined_metric_sources)
            prec_str, prec_val = self._extract_metric_score("precision", results_str, combined_metric_sources)
            rec_str, rec_val = self._extract_metric_score("recall", results_str, combined_metric_sources)
            f1_str, f1_val = self._extract_metric_score("f1", results_str, combined_metric_sources)

            col = PaperComparisonColumn(
                paper_id=p.id,
                title=p.title,
                authors=p.authors or "Unknown Authors",
                year=p.publication_year,
                journal=p.journal or "N/A",
                doi=p.doi or "N/A",
                research_problem=ai_data.get("research_problem", "Not specified"),
                objectives=ai_data.get("objectives", ["Formulate proposed model architecture."]),
                dataset=ai_data.get("dataset_analysis", "Benchmark empirical dataset"),
                algorithm=", ".join(ai_data.get("algorithms_used", ["Statistical Model"])),
                model=ai_data.get("research_category", "Machine Learning Model"),
                accuracy=acc_str,
                precision=prec_str,
                recall=rec_str,
                f1_score=f1_str,
                metrics_numeric=MetricScores(
                    accuracy=acc_val,
                    precision=prec_val,
                    recall=rec_val,
                    f1_score=f1_val,
                ),
                advantages=ai_data.get("advantages", ["High predictive performance."]),
                limitations=ai_data.get("limitations", ["Requires compute scalability."]),
                future_work=ai_data.get("future_scope", "Extending dataset coverage."),
                research_gap=ai_data.get("research_gap", "Bridging theoretical limitations."),
                novel_contributions=ai_data.get("novel_contributions", ["Novel formulation for literature analysis."]),
            )
            columns.append(col)

        return ComparisonMatrixResponse(
            total_papers=len(columns),
            dimensions=self.DIMENSIONS,
            papers=columns,
        )

    def _extract_metric_score(
        self, metric_name: str, results_str: str, metrics_list: List[str]
    ) -> Tuple[str, Optional[float]]:
        """Utility extracting metric display string and numeric float value. Returns 'Not reported' if not in text."""
        text = (results_str + " " + " ".join(metrics_list)).lower()

        # Negative context guards: words preceding/following numbers that represent non-performance parameters
        negative_words = {"dropout", "learning rate", "lr", "decay", "momentum", "ratio", "threshold", "temperature", "split", "subset", "reduction", "downsample", "speedup"}

        # 1. Match 'accuracy: 92.4%' or 'accuracy of 92.4%' or 'accuracy reached 92.4%' (within 25 chars)
        match1 = re.search(rf"\b{metric_name}\b[^\d\.\n]{{0,30}}?(\d{{2}}(?:\.\d{{1,2}})?)\s*%", text)
        if match1:
            snippet = text[max(0, match1.start() - 20) : min(len(text), match1.end() + 20)]
            if not any(neg in snippet for neg in negative_words):
                try:
                    val = float(match1.group(1))
                    return f"{val}%", val
                except Exception:
                    pass

        # 2. Match '93.4% accuracy' or '93.4% top-1 accuracy' (within 20 chars)
        match2 = re.search(rf"(\d{{2}}(?:\.\d{{1,2}})?)\s*%\s*(?:[a-z0-9\-]+\s+){{0,2}}{metric_name}\b", text)
        if match2:
            snippet = text[max(0, match2.start() - 20) : min(len(text), match2.end() + 20)]
            if not any(neg in snippet for neg in negative_words):
                try:
                    val = float(match2.group(1))
                    return f"{val}%", val
                except Exception:
                    pass

        # 3. Match decimal format specifically for f1 / precision / recall (e.g. 'f1 score of 0.88' or 'f1: 0.884')
        dec_match1 = re.search(rf"\b{metric_name}\b[^\d\.\n]{{0,30}}?(0\.\d{{2,4}})\b", text)
        if dec_match1:
            snippet = text[max(0, dec_match1.start() - 20) : min(len(text), dec_match1.end() + 20)]
            if not any(neg in snippet for neg in negative_words):
                try:
                    val = round(float(dec_match1.group(1)) * 100.0, 1)
                    return f"{dec_match1.group(1)} ({val}%)", val
                except Exception:
                    pass

        dec_match2 = re.search(rf"(0\.\d{{2,4}})\s*(?:[a-z0-9\-]+\s+){{0,2}}{metric_name}\b", text)
        if dec_match2:
            snippet = text[max(0, dec_match2.start() - 20) : min(len(text), dec_match2.end() + 20)]
            if not any(neg in snippet for neg in negative_words):
                try:
                    val = round(float(dec_match2.group(1)) * 100.0, 1)
                    return f"{dec_match2.group(1)} ({val}%)", val
                except Exception:
                    pass

        return "Not reported in excerpt", None

    def export_csv(self, matrix: ComparisonMatrixResponse) -> str:
        """Exports comparative matrix into CSV string format."""
        output = io.StringIO()
        writer = csv.writer(output)

        # Header row: Dimension | Paper 1 Title | Paper 2 Title ...
        headers = ["Dimension / Feature"] + [p.title for p in matrix.papers]
        writer.writerow(headers)

        # Rows for metadata
        writer.writerow(["Authors"] + [p.authors for p in matrix.papers])
        writer.writerow(["Publication Year"] + [str(p.year or "N/A") for p in matrix.papers])
        writer.writerow(["Journal"] + [p.journal for p in matrix.papers])
        writer.writerow(["DOI"] + [p.doi for p in matrix.papers])

        # Rows for 14 Scientific Dimensions
        writer.writerow(["Research Problem"] + [p.research_problem for p in matrix.papers])
        writer.writerow(["Objectives"] + ["; ".join(p.objectives) for p in matrix.papers])
        writer.writerow(["Dataset"] + [p.dataset for p in matrix.papers])
        writer.writerow(["Algorithm"] + [p.algorithm for p in matrix.papers])
        writer.writerow(["Model"] + [p.model for p in matrix.papers])
        writer.writerow(["Accuracy Score"] + [p.accuracy for p in matrix.papers])
        writer.writerow(["Precision Score"] + [p.precision for p in matrix.papers])
        writer.writerow(["Recall Score"] + [p.recall for p in matrix.papers])
        writer.writerow(["F1 Score"] + [p.f1_score for p in matrix.papers])
        writer.writerow(["Advantages"] + ["; ".join(p.advantages) for p in matrix.papers])
        writer.writerow(["Limitations"] + ["; ".join(p.limitations) for p in matrix.papers])
        writer.writerow(["Future Work"] + [p.future_work for p in matrix.papers])
        writer.writerow(["Research Gap"] + [p.research_gap for p in matrix.papers])
        writer.writerow(["Novel Contributions"] + ["; ".join(p.novel_contributions) for p in matrix.papers])

        return output.getvalue()


comparison_service = ComparisonService()
