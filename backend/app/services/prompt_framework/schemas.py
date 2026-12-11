from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class PromptMetadataSchema(BaseModel):
    name: str
    version: str
    description: str
    template_variables: List[str]


class PromptExecuteRequest(BaseModel):
    prompt_name: str
    version: Optional[str] = "1.0.0"
    paper_id: Optional[int] = None
    input_data: Dict[str, Any] = Field(default_factory=dict)


class PromptChainRequest(BaseModel):
    prompt_names: List[str]
    paper_id: Optional[int] = None
    initial_input: Dict[str, Any] = Field(default_factory=dict)


class PromptTelemetryLog(BaseModel):
    prompt_name: str
    version: str
    execution_time_ms: float
    input_valid: bool
    output_valid: bool
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class PromptExecutionResult(BaseModel):
    prompt_name: str
    version: str
    output: Dict[str, Any]
    telemetry: PromptTelemetryLog


class PromptChainResult(BaseModel):
    chain_length: int
    steps: List[PromptExecutionResult]
    final_output: Dict[str, Any]
