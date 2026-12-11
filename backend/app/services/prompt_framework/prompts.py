from typing import List, Optional, Type
from pydantic import BaseModel, Field
from app.services.prompt_framework.base_prompt import BaseStructuredPrompt


# ==========================================
# 1. SummaryPrompt
# ==========================================
class SummaryInputSchema(BaseModel):
    title: str
    abstract: Optional[str] = ""
    keywords: Optional[str] = ""


class SummaryOutputSchema(BaseModel):
    executive_summary: str
    key_takeaways: List[str]
    research_domain: str


class SummaryPrompt(BaseStructuredPrompt):
    @property
    def name(self) -> str:
        return "SummaryPrompt"

    @property
    def version(self) -> str:
        return "2.1.0"

    @property
    def description(self) -> str:
        return "Generates a deep, multi-layered executive literature summary and technical takeaways for scientific papers."

    @property
    def template(self) -> str:
        return (
            "You are a senior scientific literature analyst. Conduct a deep, multi-layered synthesis of the following research paper rather than a brief one-line overview.\n\n"
            "Paper Title: {title}\n"
            "Abstract: {abstract}\n"
            "Keywords: {keywords}\n\n"
            "Instructions:\n"
            "1. Executive Summary (4-6 detailed sentences): Articulate (a) the exact scientific/engineering bottleneck addressed, (b) the core hypothesis and proposed architectural/methodological mechanism, (c) the experimental or theoretical validation setup, and (d) the concrete quantitative or qualitative findings.\n"
            "2. Key Takeaways (4-6 substantive bullet points): Each takeaway must be a complete, self-contained technical insight explaining *what* was done, *how* it works, and *why* it matters—avoid one-line or vague statements.\n"
            "3. Research Domain: Specify the precise primary research domain and subfield.\n\n"
            "Anti-Hallucination Constraints:\n"
            "- Ground every factual claim, number, dataset, and method exclusively in the provided text.\n"
            "- Clearly distinguish directly reported paper findings from analytical synthesis.\n"
            "- If any requested detail is absent from the provided text, explicitly state: 'This information is not available in the provided research paper.'\n"
            "- Never invent external benchmarks, statistics, authors, or citations."
        )

    @property
    def input_schema(self) -> Type[BaseModel]:
        return SummaryInputSchema

    @property
    def output_schema(self) -> Type[BaseModel]:
        return SummaryOutputSchema


# ==========================================
# 2. MethodologyPrompt
# ==========================================
class MethodologyInputSchema(BaseModel):
    title: str
    abstract: Optional[str] = ""
    methodology_text: Optional[str] = ""


class MethodologyOutputSchema(BaseModel):
    methodology: str
    algorithms_used: List[str]
    architectural_innovations: List[str]


class MethodologyPrompt(BaseStructuredPrompt):
    @property
    def name(self) -> str:
        return "MethodologyPrompt"

    @property
    def version(self) -> str:
        return "2.1.0"

    @property
    def description(self) -> str:
        return "Deconstructs end-to-end methodological pipeline, algorithms, mathematical formulations, and architectural innovations in depth."

    @property
    def template(self) -> str:
        return (
            "You are a senior computer science and ML systems reviewer. Deconstruct the complete methodological design of this research paper in technical depth.\n\n"
            "Paper Title: {title}\n"
            "Abstract: {abstract}\n"
            "Methodology Text: {methodology_text}\n\n"
            "Instructions:\n"
            "1. Methodology (deep multi-sentence technical breakdown): Trace the end-to-end pipeline from inputs/representations through core transformations, training or inference objectives, and outputs. Explain how each stage interacts.\n"
            "2. Algorithms Used (detailed list): Enumerate every explicitly named algorithm, model family, loss function, optimization procedure, or mathematical formulation—including its specific role in the pipeline.\n"
            "3. Architectural Innovations (detailed list): Explain the concrete structural or algorithmic mechanisms that differentiate this approach from prior baselines, including why each design choice is introduced.\n\n"
            "Anti-Hallucination Constraints:\n"
            "- Only include algorithms, equations, hyperparameters, or pipeline stages explicitly present in the provided text.\n"
            "- Avoid generic one-line summaries; reference concrete mechanics stated in the paper.\n"
            "- If methodological details are missing from the provided text, state: 'This information is not available in the provided research paper.'"
        )

    @property
    def input_schema(self) -> Type[BaseModel]:
        return MethodologyInputSchema

    @property
    def output_schema(self) -> Type[BaseModel]:
        return MethodologyOutputSchema


# ==========================================
# 3. DatasetPrompt
# ==========================================
class DatasetInputSchema(BaseModel):
    title: str
    abstract: Optional[str] = ""


class DatasetOutputSchema(BaseModel):
    dataset_analysis: str
    benchmark_datasets: List[str]
    data_preprocessing: str


class DatasetPrompt(BaseStructuredPrompt):
    @property
    def name(self) -> str:
        return "DatasetPrompt"

    @property
    def version(self) -> str:
        return "2.1.0"

    @property
    def description(self) -> str:
        return "Performs deep audit of benchmark datasets, corpus scale, splits, modalities, and preprocessing protocols."

    @property
    def template(self) -> str:
        return (
            "You are an experimental machine learning auditor. Perform a thorough, fine-grained audit of the dataset and experimental data specifications in this paper.\n\n"
            "Paper Title: {title}\n"
            "Abstract: {abstract}\n\n"
            "Instructions:\n"
            "1. Dataset Analysis (detailed multi-sentence breakdown): Examine dataset domains, modalities, sample/token/document counts, train/validation/test splits, annotation protocols, and evaluation tasks.\n"
            "2. Benchmark Datasets (explicit list): List every formal benchmark dataset or corpus explicitly named in the paper along with its task context.\n"
            "3. Data Preprocessing (detailed description): Document tokenization, filtering, normalization, augmentation, or curation steps described by the authors.\n\n"
            "Anti-Hallucination Constraints:\n"
            "- If no standard benchmark dataset is named in the provided text, explicitly state: 'This information is not available in the provided research paper.'\n"
            "- Never invent dataset names (such as ImageNet, GLUE, or SQuAD), sample counts, or split ratios not present in the source text."
        )

    @property
    def input_schema(self) -> Type[BaseModel]:
        return DatasetInputSchema

    @property
    def output_schema(self) -> Type[BaseModel]:
        return DatasetOutputSchema


# ==========================================
# 4. MetricsPrompt
# ==========================================
class MetricsInputSchema(BaseModel):
    title: str
    abstract: Optional[str] = ""


class MetricsOutputSchema(BaseModel):
    evaluation_metrics: List[str]
    results: str
    baseline_comparisons: List[str]


class MetricsPrompt(BaseStructuredPrompt):
    @property
    def name(self) -> str:
        return "MetricsPrompt"

    @property
    def version(self) -> str:
        return "2.1.0"

    @property
    def description(self) -> str:
        return "Extracts quantitative evaluation metrics, exact empirical deltas, and baseline benchmark comparisons in depth."

    @property
    def template(self) -> str:
        return (
            "You are an empirical evaluation specialist. Conduct a rigorous quantitative audit of the experimental outcomes reported in this study.\n\n"
            "Paper Title: {title}\n"
            "Abstract: {abstract}\n\n"
            "Instructions:\n"
            "1. Evaluation Metrics (detailed list): Enumerate every quantitative metric reported (e.g., accuracy, BLEU, F1, ROUGE, perplexity, latency, parameter count), noting what aspect of performance each metric measures.\n"
            "2. Results (deep multi-sentence synthesis): Detail the exact empirical scores, relative/absolute gains, ablation outcomes, and efficiency trade-offs reported in the paper.\n"
            "3. Baseline Comparisons (detailed list): List every baseline model or prior state-of-the-art system compared against, including the reported comparison context.\n\n"
            "Anti-Hallucination Constraints:\n"
            "- Only report exact numerical figures, percentages, and model names explicitly stated in the provided text.\n"
            "- If metrics, numbers, or baselines are not reported, explicitly state: 'This information is not available in the provided research paper.' rather than estimating."
        )

    @property
    def input_schema(self) -> Type[BaseModel]:
        return MetricsInputSchema

    @property
    def output_schema(self) -> Type[BaseModel]:
        return MetricsOutputSchema


# ==========================================
# 5. GapPrompt
# ==========================================
class GapInputSchema(BaseModel):
    title: str
    abstract: Optional[str] = ""


class GapOutputSchema(BaseModel):
    research_gap: str
    unresolved_challenges: List[str]
    limitations: List[str]


class GapPrompt(BaseStructuredPrompt):
    @property
    def name(self) -> str:
        return "GapPrompt"

    @property
    def version(self) -> str:
        return "2.1.0"

    @property
    def description(self) -> str:
        return "Performs deep critical analysis of literature gaps, unresolved bottlenecks, and methodological limitations."

    @property
    def template(self) -> str:
        return (
            "You are a senior scientific critic. Conduct a deep, structured analysis of the literature gaps, unresolved technical bottlenecks, and methodological limitations.\n\n"
            "Paper Title: {title}\n"
            "Abstract: {abstract}\n\n"
            "Instructions:\n"
            "1. Research Gap (deep multi-sentence analysis): Explain the exact conceptual, empirical, or scalability gap in prior literature that motivated this work and how the paper positions itself against it.\n"
            "2. Unresolved Challenges (detailed list): Identify concrete technical bottlenecks, failure modes, or open questions that remain unaddressed.\n"
            "3. Limitations (detailed list): Document explicit constraints, scope boundaries, compute/data assumptions, or evaluation limitations.\n\n"
            "Anti-Hallucination Constraints:\n"
            "- Clearly distinguish limitations explicitly acknowledged in the provided paper text from analytical caveats.\n"
            "- If specific limitations are not stated in the provided text, state: 'This information is not available in the provided research paper.'"
        )

    @property
    def input_schema(self) -> Type[BaseModel]:
        return GapInputSchema

    @property
    def output_schema(self) -> Type[BaseModel]:
        return GapOutputSchema


# ==========================================
# 6. FuturePrompt
# ==========================================
class FutureInputSchema(BaseModel):
    title: str
    abstract: Optional[str] = ""


class FutureOutputSchema(BaseModel):
    future_scope: str
    proposed_extensions: List[str]
    potential_applications: List[str]


class FuturePrompt(BaseStructuredPrompt):
    @property
    def name(self) -> str:
        return "FuturePrompt"

    @property
    def version(self) -> str:
        return "2.1.0"

    @property
    def description(self) -> str:
        return "Synthesizes deep future research trajectories, concrete architectural/experimental extensions, and domain applications."

    @property
    def template(self) -> str:
        return (
            "You are a principal research strategist. Synthesize a deep, actionable roadmap of future research directions, extensions, and real-world applications.\n\n"
            "Paper Title: {title}\n"
            "Abstract: {abstract}\n\n"
            "Instructions:\n"
            "1. Future Scope (deep multi-sentence roadmap): Articulate both author-stated future directions and logical next-stage investigations directly grounded in the paper's findings.\n"
            "2. Proposed Extensions (detailed list): Formulate concrete, testable methodological, theoretical, or experimental extensions (specifying what changes and what hypothesis it tests).\n"
            "3. Potential Applications (detailed list): Identify specific downstream domains and practical use cases supported by the paper's capabilities.\n\n"
            "Anti-Hallucination Constraints:\n"
            "- Ground every proposed extension in the actual methods, datasets, and limitations present in the provided text.\n"
            "- Clearly separate explicit author-stated future work from analytical recommendations."
        )

    @property
    def input_schema(self) -> Type[BaseModel]:
        return FutureInputSchema

    @property
    def output_schema(self) -> Type[BaseModel]:
        return FutureOutputSchema


# ==========================================
# 7. ComparisonPrompt
# ==========================================
class ComparisonInputSchema(BaseModel):
    title: str
    abstract: Optional[str] = ""
    baseline_approaches: Optional[List[str]] = Field(default_factory=list)


class ComparisonOutputSchema(BaseModel):
    comparative_summary: str
    advantages_over_baselines: List[str]
    tradeoffs: List[str]


class ComparisonPrompt(BaseStructuredPrompt):
    @property
    def name(self) -> str:
        return "ComparisonPrompt"

    @property
    def version(self) -> str:
        return "2.1.0"

    @property
    def description(self) -> str:
        return "Conducts deep, multi-dimensional comparative analysis against baseline scientific approaches and trade-offs."

    @property
    def template(self) -> str:
        return (
            "You are a senior comparative literature reviewer. Conduct a deep, balanced comparative evaluation of this approach against competing paradigms.\n\n"
            "Paper Title: {title}\n"
            "Abstract: {abstract}\n"
            "Baselines: {baseline_approaches}\n\n"
            "Instructions:\n"
            "1. Comparative Summary (deep multi-sentence analysis): Analyze how the proposed method differs mechanistically and empirically from prior paradigms across accuracy, generalization, and scalability.\n"
            "2. Advantages Over Baselines (detailed list): Enumerate concrete technical advantages grounded in the paper's architecture and reported results.\n"
            "3. Trade-offs (detailed list): Detail computational, memory, data-efficiency, interpretability, or hyperparameter sensitivity trade-offs.\n\n"
            "Anti-Hallucination Constraints:\n"
            "- Only cite baseline names and quantitative comparisons present in the provided text or Baselines input.\n"
            "- If baseline comparison metrics are absent, state: 'This information is not available in the provided research paper.'"
        )

    @property
    def input_schema(self) -> Type[BaseModel]:
        return ComparisonInputSchema

    @property
    def output_schema(self) -> Type[BaseModel]:
        return ComparisonOutputSchema


# ==========================================
# 8. ReviewPrompt
# ==========================================
class ReviewInputSchema(BaseModel):
    title: str
    abstract: Optional[str] = ""


class ReviewOutputSchema(BaseModel):
    peer_review_critique: str
    methodological_rigor_score: float
    strengths: List[str]
    weaknesses: List[str]


class ReviewPrompt(BaseStructuredPrompt):
    @property
    def name(self) -> str:
        return "ReviewPrompt"

    @property
    def version(self) -> str:
        return "2.1.0"

    @property
    def description(self) -> str:
        return "Synthesizes deep peer-review grade critical assessment, threats to validity, and calibrated rigor score."

    @property
    def template(self) -> str:
        return (
            "You are a senior conference area chair / program committee reviewer. Conduct a comprehensive, peer-review-grade critical evaluation of this paper.\n\n"
            "Paper Title: {title}\n"
            "Abstract: {abstract}\n\n"
            "Instructions:\n"
            "1. Peer Review Critique (deep multi-sentence assessment): Evaluate novelty, technical soundness, empirical completeness, and clarity of claims.\n"
            "2. Methodological Rigor Score (1.0 to 10.0): Assign a calibrated score justified strictly by the evidence provided.\n"
            "3. Strengths (3-5 detailed points): Provide specific technical justifications grounded in the paper's design and findings.\n"
            "4. Weaknesses (3-5 detailed points): Identify specific threats to internal/external validity, missing ablations, or unverified assumptions.\n\n"
            "Anti-Hallucination Constraints:\n"
            "- Base every strength, weakness, and score strictly on the provided paper text.\n"
            "- Do not invent missing experimental results or unstated baselines."
        )

    @property
    def input_schema(self) -> Type[BaseModel]:
        return ReviewInputSchema

    @property
    def output_schema(self) -> Type[BaseModel]:
        return ReviewOutputSchema


# ==========================================
# 9. CitationPrompt
# ==========================================
class CitationInputSchema(BaseModel):
    title: str
    authors: Optional[str] = ""
    journal: Optional[str] = ""


class CitationOutputSchema(BaseModel):
    bibtex_citation: str
    key_foundational_works: List[str]
    impact_factor_assessment: str


class CitationPrompt(BaseStructuredPrompt):
    @property
    def name(self) -> str:
        return "CitationPrompt"

    @property
    def version(self) -> str:
        return "2.1.0"

    @property
    def description(self) -> str:
        return "Formats verified BibTeX citations and provides deep bibliographic and scientific impact assessment."

    @property
    def template(self) -> str:
        return (
            "You are a bibliographic indexing and scientometrics specialist. Produce a complete citation record and impact assessment for this publication.\n\n"
            "Paper Title: {title}\n"
            "Authors: {authors}\n"
            "Journal/Conference: {journal}\n\n"
            "Instructions:\n"
            "1. BibTeX Citation: Generate a syntactically valid, clean BibTeX entry using only the provided metadata (do not invent DOIs, page ranges, or publication years if absent).\n"
            "2. Key Foundational Works (detailed list): Note foundational topics or works directly referenced or implied by the paper's domain context, clearly marking any unverified metadata.\n"
            "3. Impact Factor Assessment (multi-sentence analysis): Evaluate the publication venue context and likely scholarly reach based strictly on the provided title, authors, and venue.\n\n"
            "Anti-Hallucination Constraints:\n"
            "- Never fabricate DOI numbers, URLs, volume/issue numbers, or co-authors not present in the input.\n"
            "- Ensure the BibTeX entry has valid syntax with matching braces."
        )

    @property
    def input_schema(self) -> Type[BaseModel]:
        return CitationInputSchema

    @property
    def output_schema(self) -> Type[BaseModel]:
        return CitationOutputSchema
