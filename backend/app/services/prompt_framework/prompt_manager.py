from typing import Any, Dict, List, Optional
from app.core.logging_config import logger
from app.services.prompt_framework.base_prompt import BaseStructuredPrompt
from app.services.prompt_framework.prompts import (
    CitationPrompt,
    ComparisonPrompt,
    DatasetPrompt,
    FuturePrompt,
    GapPrompt,
    MethodologyPrompt,
    MetricsPrompt,
    ReviewPrompt,
    SummaryPrompt,
)
from app.services.prompt_framework.schemas import (
    PromptChainResult,
    PromptExecutionResult,
    PromptMetadataSchema,
)


class PromptManager:
    """
    Central Manager and Factory for the Reusable Structured Prompting Framework.
    Manages prompt registration, version resolution, execution, and chaining pipelines.
    """

    def __init__(self):
        self._registry: Dict[str, Dict[str, BaseStructuredPrompt]] = {}
        self._initialize_default_prompts()

    def _initialize_default_prompts(self):
        """Registers default framework prompt instances."""
        defaults = [
            SummaryPrompt(),
            MethodologyPrompt(),
            DatasetPrompt(),
            MetricsPrompt(),
            GapPrompt(),
            FuturePrompt(),
            ComparisonPrompt(),
            ReviewPrompt(),
            CitationPrompt(),
        ]
        for prompt in defaults:
            self.register_prompt(prompt)

    def register_prompt(self, prompt: BaseStructuredPrompt):
        """Registers a prompt instance by name and version."""
        name = prompt.name
        version = prompt.version
        if name not in self._registry:
            self._registry[name] = {}
        self._registry[name][version] = prompt
        logger.info(f"Registered structured prompt '{name}' (v{version}) in PromptManager.")

    def get_prompt(self, name: str, version: Optional[str] = None) -> BaseStructuredPrompt:
        """Retrieves a registered prompt by name and version (latest if version not specified)."""
        if name not in self._registry:
            raise KeyError(f"Prompt '{name}' is not registered in PromptManager.")

        versions = self._registry[name]
        if version and version in versions:
            return versions[version]

        # Return latest registered version if exact version is unspecified
        latest_version = max(versions.keys())
        return versions[latest_version]

    def list_prompts(self) -> List[PromptMetadataSchema]:
        """Lists all registered prompts with metadata and template signatures."""
        metadata_list = []
        for name, versions in self._registry.items():
            for ver, prompt in versions.items():
                metadata_list.append(
                    PromptMetadataSchema(
                        name=prompt.name,
                        version=prompt.version,
                        description=prompt.description,
                        template_variables=list(prompt.input_schema.model_fields.keys()),
                    )
                )
        return metadata_list

    async def execute_prompt(
        self, name: str, input_data: Dict[str, Any], version: Optional[str] = None
    ) -> PromptExecutionResult:
        """Executes a single structured prompt independently."""
        prompt = self.get_prompt(name, version)
        result = await prompt.execute(input_data)
        return PromptExecutionResult(
            prompt_name=result["prompt_name"],
            version=result["version"],
            output=result["output"],
            telemetry=result["telemetry"],
        )

    async def chain_prompts(
        self, prompt_names: List[str], initial_input: Dict[str, Any]
    ) -> PromptChainResult:
        """
        Executes a multi-prompt chaining pipeline.
        Output of step N enriches input context for step N+1.
        """
        logger.info(f"Initiating prompt chaining pipeline with steps: {prompt_names}")
        current_context = dict(initial_input)
        step_results: List[PromptExecutionResult] = []

        for step_idx, name in enumerate(prompt_names):
            logger.info(f"Chain Step {step_idx + 1}/{len(prompt_names)}: Executing '{name}'")
            res = await self.execute_prompt(name, current_context)
            step_results.append(res)

            # Enrich current context with output fields from step N
            current_context.update(res.output)

        return PromptChainResult(
            chain_length=len(prompt_names),
            steps=step_results,
            final_output=current_context,
        )


prompt_manager = PromptManager()
