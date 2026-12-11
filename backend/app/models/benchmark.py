from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship
from app.core.database import Base


class BenchmarkExperimentResult(Base):
    __tablename__ = "benchmark_experiment_results"

    id = Column(Integer, primary_key=True, index=True)
    paper_title = Column(String(255), nullable=False)
    domain = Column(String(100), nullable=False)
    method_name = Column(String(100), nullable=False)  # "Zero-Shot", "Basic", "Chain-of-Thought", "Few-Shot", "Proposed Structured Framework"
    
    # Core Metrics
    accuracy_score = Column(Float, nullable=False)
    completeness_score = Column(Float, nullable=False)
    consistency_score = Column(Float, nullable=False)
    relevance_score = Column(Float, nullable=False)
    hallucination_rate = Column(Float, nullable=False)
    
    # Refined Design Scores
    schema_adherence_score = Column(Float, nullable=False)
    structural_reliability_score = Column(Float, nullable=False)
    
    # Automated Scoring Metrics
    precision = Column(Float, nullable=False)
    recall = Column(Float, nullable=False)
    f1_score = Column(Float, nullable=False)
    rouge_1 = Column(Float, nullable=False)
    rouge_2 = Column(Float, nullable=False)
    rouge_l = Column(Float, nullable=False)
    semantic_similarity = Column(Float, nullable=False)
    
    # Performance & Cost
    execution_time_ms = Column(Float, nullable=False)
    input_tokens = Column(Integer, nullable=False)
    output_tokens = Column(Integer, nullable=False)
    estimated_cost_usd = Column(Float, nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
