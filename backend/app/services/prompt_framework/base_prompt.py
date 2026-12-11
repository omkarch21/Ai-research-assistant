import json
import time
from abc import ABC, abstractmethod
from typing import Any, Dict, Type
from pydantic import BaseModel, ValidationError
from app.core.logging_config import logger
from app.services.ai_engine.ai_service import ai_service
from app.services.prompt_framework.schemas import PromptTelemetryLog


class BaseStructuredPrompt(ABC):
    """
    Abstract Base Class for independent, reusable structured prompt classes.
    Follows SOLID design principles with strict input/output validation and telemetry logging.
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """Unique identifier name of the prompt."""
        pass

    @property
    @abstractmethod
    def version(self) -> str:
        """Version string (e.g., '1.0.0')."""
        pass

    @property
    @abstractmethod
    def description(self) -> str:
        """Human-readable documentation of what this prompt accomplishes."""
        pass

    @property
    @abstractmethod
    def template(self) -> str:
        """System prompt template string containing placeholders."""
        pass

    @property
    @abstractmethod
    def input_schema(self) -> Type[BaseModel]:
        """Pydantic model for input data validation."""
        pass

    @property
    @abstractmethod
    def output_schema(self) -> Type[BaseModel]:
        """Pydantic model for output JSON data validation."""
        pass

    def validate_input(self, data: Dict[str, Any]) -> BaseModel:
        """Validates input payload against input_schema."""
        return self.input_schema.model_validate(data)

    def format_prompt(self, validated_input: BaseModel) -> str:
        """Formats the system prompt template using validated input attributes."""
        input_dict = validated_input.model_dump()
        return self.template.format(**input_dict)

    async def execute(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Executes the structured prompt asynchronously:
        1. Validates input schema
        2. Formats prompt template
        3. Calls AI service (or fallback)
        4. Validates structured JSON output schema
        5. Logs telemetry performance metrics
        """
        start_time = time.time()
        input_valid = True
        output_valid = True

        # Step 1: Input Validation
        try:
            validated_input = self.validate_input(input_data)
        except ValidationError as e:
            logger.warning(f"Input validation error for prompt '{self.name}': {e}")
            input_valid = False
            # Fallback to loose model dump if validation fails
            validated_input = self.input_schema.model_construct(**input_data)

        # Step 2: Format prompt
        formatted_prompt = self.format_prompt(validated_input)

        # Step 3: AI Execution (request exact output_schema JSON keys first, fallback to canonical analyzer)
        title = input_data.get("title", "Research Paper")
        abstract = input_data.get("abstract", "")
        keywords = input_data.get("keywords", "")

        schema_spec = {
            fname: getattr(finfo.annotation, "__name__", str(finfo.annotation))
            for fname, finfo in self.output_schema.model_fields.items()
        }
        raw_output: Dict[str, Any] = {}
        try:
            from app.services.prompt_framework.anti_hallucination import ANTI_HALLUCINATION_SYSTEM_RULES

            chat_messages = [
                {
                    "role": "system",
                    "content": (
                        f"{ANTI_HALLUCINATION_SYSTEM_RULES}\n\n"
                        "Return ONLY a single valid JSON object (no markdown fences) matching this exact schema:\n"
                        f"{json.dumps(schema_spec)}"
                    ),
                },
                {
                    "role": "user",
                    "content": formatted_prompt,
                },
            ]
            chat_raw = await ai_service.generate_chat_completion(
                messages=chat_messages,
                temperature=0.2,
                max_tokens=1200,
            )
            if chat_raw:
                parsed = ai_service._parse_json_response(chat_raw)
                if isinstance(parsed, dict) and parsed:
                    raw_output = parsed
        except Exception as e:
            logger.warning(f"Schema-targeted prompt execution failed for '{self.name}': {e}")

        if not raw_output:
            raw_output = await ai_service.analyze_paper_content(
                title=title,
                abstract=abstract,
                keywords=keywords,
                full_text=formatted_prompt,
            )

        # Step 4: Output Validation
        try:
            validated_output = self.output_schema.model_validate(raw_output)
            final_json = validated_output.model_dump()
        except ValidationError:
            # Populate missing fields honestly with explicit ungenerated markers
            adapted = {}
            for field_name in self.output_schema.model_fields.keys():
                if field_name in raw_output:
                    adapted[field_name] = raw_output[field_name]
                elif field_name == "executive_summary":
                    adapted[field_name] = raw_output.get("executive_summary") or f"Summary for '{title}' (Model did not output field)."
                elif field_name == "key_takeaways":
                    adapted[field_name] = raw_output.get("objectives") or ["Field not generated by model."]
                elif field_name == "research_domain":
                    adapted[field_name] = raw_output.get("research_category") or "Not specified"
                elif field_name == "methodology":
                    adapted[field_name] = raw_output.get("methodology") or "Methodology details not generated in model output."
                elif field_name == "algorithms_used":
                    adapted[field_name] = raw_output.get("algorithms_used") or ["Not specified"]
                elif field_name == "architectural_innovations":
                    adapted[field_name] = raw_output.get("novel_contributions") or ["Not specified"]
                elif field_name == "dataset_analysis":
                    adapted[field_name] = raw_output.get("dataset_analysis") or "Dataset information not provided."
                elif field_name == "benchmark_datasets":
                    adapted[field_name] = ["Not specified in model output"]
                elif field_name == "data_preprocessing":
                    adapted[field_name] = "Not reported"
                elif field_name == "evaluation_metrics":
                    adapted[field_name] = raw_output.get("evaluation_metrics") or ["Not reported"]
                elif field_name == "results":
                    adapted[field_name] = raw_output.get("results") or "Results not specified in output."
                elif field_name == "baseline_comparisons":
                    adapted[field_name] = ["None reported"]
                elif field_name == "research_gap":
                    adapted[field_name] = raw_output.get("research_gap") or "Not specified in model output."
                elif field_name == "unresolved_challenges":
                    adapted[field_name] = ["Unspecified"]
                elif field_name == "limitations":
                    adapted[field_name] = raw_output.get("limitations") or ["Not specified in model output."]
                elif field_name == "future_scope":
                    adapted[field_name] = raw_output.get("future_scope") or "Future scope not specified."
                elif field_name == "proposed_extensions":
                    adapted[field_name] = ["None specified"]
                elif field_name == "potential_applications":
                    adapted[field_name] = raw_output.get("applications") or ["Not specified"]
                elif field_name == "comparative_summary":
                    adapted[field_name] = f"Comparative summary for '{title}' (Field not generated)."
                elif field_name == "advantages_over_baselines":
                    adapted[field_name] = raw_output.get("advantages") or ["Not specified"]
                elif field_name == "tradeoffs":
                    adapted[field_name] = ["Not specified"]
                elif field_name == "peer_review_critique":
                    adapted[field_name] = f"Peer review critique for '{title}' (Field not generated)."
                elif field_name == "methodological_rigor_score":
                    adapted[field_name] = 5.0
                elif field_name == "strengths":
                    adapted[field_name] = ["Not specified"]
                elif field_name == "weaknesses":
                    adapted[field_name] = ["Not specified"]
                elif field_name == "bibtex_citation":
                    adapted[field_name] = f"@article{{study,\n  title={{{title}}}\n}}"
                elif field_name == "key_foundational_works":
                    adapted[field_name] = ["Unspecified"]
                elif field_name == "impact_factor_assessment":
                    adapted[field_name] = "Assessment not available."
                else:
                    adapted[field_name] = "N/A"
            
            try:
                validated_output = self.output_schema.model_validate(adapted)
                final_json = validated_output.model_dump()
                output_valid = False  # Mark false because fallback was required
            except Exception:
                output_valid = False
                final_json = raw_output

        execution_time_ms = round((time.time() - start_time) * 1000, 2)

        # Step 5: Telemetry Log
        telemetry = PromptTelemetryLog(
            prompt_name=self.name,
            version=self.version,
            execution_time_ms=execution_time_ms,
            input_valid=input_valid,
            output_valid=output_valid,
        )

        logger.info(
            f"Executed prompt '{self.name}' v{self.version} in {execution_time_ms}ms "
            f"[Input Valid: {input_valid}, Output Valid: {output_valid}]"
        )

        return {
            "prompt_name": self.name,
            "version": self.version,
            "output": final_json,
            "telemetry": telemetry.model_dump(),
        }
