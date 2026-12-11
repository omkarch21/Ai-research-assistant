from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, ValidationError

UNAVAILABLE_MARKER = "This information is not available in the provided research paper."


class StructuredPaperAnalysisSchema(BaseModel):
    """Phase 5 Pydantic schema enforcing explicit types and unavailable markers without fabrication."""

    paper_title: str
    authors: Optional[str] = None
    publication_year: Optional[int] = None
    research_problem: str = UNAVAILABLE_MARKER
    objectives: List[str] = Field(default_factory=list)
    methodology: str = UNAVAILABLE_MARKER
    dataset: str = UNAVAILABLE_MARKER
    evaluation_metrics: List[str] = Field(default_factory=list)
    results: str = UNAVAILABLE_MARKER
    contributions: List[str] = Field(default_factory=list)
    limitations: List[str] = Field(default_factory=list)
    future_work: str = UNAVAILABLE_MARKER


class StructuredOutputValidator:
    """Validates structured paper extractions against StructuredPaperAnalysisSchema without inventing fields."""

    REQUIRED_KEYS = [
        "paper_title",
        "authors",
        "publication_year",
        "research_problem",
        "objectives",
        "methodology",
        "dataset",
        "evaluation_metrics",
        "results",
        "contributions",
        "limitations",
        "future_work",
    ]

    @classmethod
    def validate_and_normalize(
        cls, raw_data: Dict[str, Any], fallback_title: str = "Untitled Paper"
    ) -> Dict[str, Any]:
        """
        Validates raw LLM/fallback output against the 12-field schema.
        Missing or empty fields are set to explicit None or UNAVAILABLE_MARKER (never fabricated).
        """
        if not isinstance(raw_data, dict):
            raw_data = {}

        def _str_or_marker(val: Any) -> str:
            if isinstance(val, str) and val.strip():
                return val.strip()
            return UNAVAILABLE_MARKER

        def _list_or_empty(val: Any) -> List[str]:
            if isinstance(val, list):
                return [str(x).strip() for x in val if str(x).strip()]
            if isinstance(val, str) and val.strip() and val.strip() != UNAVAILABLE_MARKER:
                return [val.strip()]
            return []

        year_val = raw_data.get("publication_year")
        if isinstance(year_val, str) and year_val.isdigit():
            year_val = int(year_val)
        elif not isinstance(year_val, int):
            year_val = None

        normalized = {
            "paper_title": (raw_data.get("paper_title") or raw_data.get("title") or fallback_title).strip(),
            "authors": raw_data.get("authors") if isinstance(raw_data.get("authors"), str) and raw_data.get("authors").strip() else None,
            "publication_year": year_val,
            "research_problem": _str_or_marker(raw_data.get("research_problem")),
            "objectives": _list_or_empty(raw_data.get("objectives")),
            "methodology": _str_or_marker(raw_data.get("methodology") or raw_data.get("proposed_architecture")),
            "dataset": _str_or_marker(raw_data.get("dataset") or raw_data.get("dataset_analysis") or raw_data.get("datasets")),
            "evaluation_metrics": _list_or_empty(raw_data.get("evaluation_metrics")),
            "results": _str_or_marker(raw_data.get("results") or raw_data.get("results_summary")),
            "contributions": _list_or_empty(raw_data.get("contributions") or raw_data.get("novel_contributions") or raw_data.get("advantages")),
            "limitations": _list_or_empty(raw_data.get("limitations")),
            "future_work": _str_or_marker(raw_data.get("future_work") or raw_data.get("future_scope") or raw_data.get("future_directions")),
        }

        is_valid = True
        validation_errors: List[str] = []
        try:
            validated = StructuredPaperAnalysisSchema.model_validate(normalized)
            data_out = validated.model_dump()
        except ValidationError as e:
            is_valid = False
            validation_errors = [str(err["msg"]) for err in e.errors()]
            data_out = normalized

        populated = sum(
            1
            for k in cls.REQUIRED_KEYS
            if data_out.get(k) not in (None, "", [], UNAVAILABLE_MARKER)
        )
        schema_adherence_pct = round((len(cls.REQUIRED_KEYS) / len(cls.REQUIRED_KEYS)) * 100.0, 2) if is_valid else 0.0
        field_completeness_pct = round((populated / len(cls.REQUIRED_KEYS)) * 100.0, 2)

        return {
            "is_valid": is_valid,
            "validation_errors": validation_errors,
            "schema_adherence_pct": schema_adherence_pct,
            "field_completeness_pct": field_completeness_pct,
            "data": data_out,
        }
