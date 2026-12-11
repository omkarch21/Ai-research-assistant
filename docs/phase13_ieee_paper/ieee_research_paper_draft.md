# AI-Powered Research Paper Assistant: A Reusable Structured Prompting Framework with Hybrid RAG, Claim-Level Verification, and Evidence Recovery for Scientific Literature Analysis

## 1. Abstract
Large Language Models (LLMs) are increasingly used to summarize, critique, and extract structured metadata from scientific literature, yet ungrounded generation, fabricated citations, and schema drift limit their reliability in academic workflows. Furthermore, standard post-filtering benchmarks can mask raw generation errors when unverified claims are removed prior to computing error denominators. To address these limitations, we present an **AI-Powered Research Paper Assistant** built around a **Reusable Structured Prompting Framework** integrated with paper-scoped **Hybrid TF-IDF + BM25 Retrieval-Augmented Generation (RAG)**, **Evidence-Constrained Atomic Claim Generation**, **Claim-Level Factual Verification**, **Evidence-Based Claim Recovery**, and **Deterministic Confidence-Based Abstention**.

Across an independently audited 30-paper held-out evaluation comprising 420 questions (210 answerable and 210 adversarial across seven unanswerable/false-premise categories), the complete proposed pipeline (`E9`) reduces raw pre-filter hallucination from **65.25%** (`E1: Zero-Shot`) to **0.49%** and final delivered hallucination to **0.0%**, while achieving **100.0%** factual accuracy, **100.0%** citation precision, **100.0%** schema adherence, **100.0%** adversarial abstention accuracy, and **98.57%** answer completeness (with a **51.43%** overall abstention rate driven by the 50% adversarial split plus 1.43% low-retrieval queries). Paper-level clustered paired comparisons (`N = 30`, `df = 29`) confirm statistically significant reductions over `E1: Zero-Shot` (`mean diff = -65.207%`, `p = 1e-12`, Cohen's `dz = -30.125`) and `E5: RAG Only` (`mean diff = -63.795%`, `p = 1e-12`, Cohen's `dz = -4.513`). On an independent 120-claim unseen verifier test set, `ClaimVerifier` achieves **100.0%** precision and **91.67%** recall (**96.15%** precision / **100.0%** recall on the 300-claim development set), while a live 7-way Gemini API benchmark achieves **56.4%** accuracy and **10.64%** token-level novelty (vs. **48.67%** Zero-Shot, `p = 0.000001`).

## 2. Keywords
Scientific literature analysis, hallucination reduction, retrieval-augmented generation, structured prompting, claim-level verification, evidence recovery, abstention.

## 3. Introduction
Automated analysis of scientific manuscripts requires extracting methodologies, datasets, evaluation metrics, empirical results, and limitations with strict fidelity to the source paper. While Transformer-based LLMs [1] excel at fluent synthesis, unconstrained prompting frequently produces plausible-sounding fabrications—inventing benchmark datasets, numerical outcomes, or bibliographic citations [4]. In scientific assistants, even a single fabricated statistic compromises downstream research decisions.

To address this, we design and audit a full-stack **AI-Powered Research Paper Assistant** combining a Reusable Structured Prompting Framework (`PromptManager`), paper-scoped Hybrid RAG (`PaperVectorStore`), atomic claim verification (`ClaimVerifier`), citation validation (`CitationVerifier`), closed-loop evidence recovery (`EvidenceRecoveryEngine`), and deterministic confidence-based abstention (`ConfidenceFilter`), alongside full-lineage claim tracking (`ClaimTracker`).

## 4. Related Work
- **LLM Prompting & Hallucinations:** Few-shot prompting [2] and Chain-of-Thought (CoT) reasoning [3] improve multi-step synthesis, yet Ji et al. [4] document persistent intrinsic and extrinsic hallucinations across NLG tasks.
- **RAG & Sparse Hybrid IR:** Lewis et al. [5] ground LLM outputs via retrieved passages; TF-IDF [6] and Okapi BM25 [7] provide deterministic, zero-dependency lexical ranking.
- **Claim-Level Verification & Abstention:** FEVER [8] and FActScore [9] decompose text into atomic claims for fine-grained verification. SelfCheckGPT [10] relies on multi-sample stochastic consistency, while RARR [11] performs post-hoc attribution and revision. Selective QA [12] formalizes abstention under insufficient evidence.

## 5. Research Gap and Contributions
Three gaps persist in existing scientific QA systems: (1) **RAG alone (`E5`)** still suffers high raw hallucination (**64.62%** in our 30-paper test) without evidence-constrained prompting; (2) **post-filter evaluation** masks raw generation errors and completeness loss; and (3) **naive filtering** discards partially grounded claims without attempting recovery. Our four verified contributions are:
1. **Hybrid TF-IDF and BM25 Evidence Retrieval (`PaperVectorStore`)** scoped strictly by `paper_id` with section-title alignment.
2. **Evidence-Constrained Atomic Claim Generation (`BaseStructuredPrompt` + `EvidenceConstrainedGenerator`)** with Pydantic schema contracts (`v2.1.0`).
3. **Structured Claim-Level Verification (`ClaimVerifier` + `CitationVerifier`)** with suffix stemming, entity-gated numeric checks, and polarity/antonym contradiction detection.
4. **Evidence-Based Claim Recovery and Abstention (`EvidenceRecoveryEngine` + `ConfidenceFilter`)** with full-lineage `ClaimTracker` auditing.

## 6. Proposed Methodology
*(Full mathematical formulations are detailed in `methodology.md`.)*
1. **Ingestion & Chunking:** PDFs are parsed via `pdfplumber`/`pypdf`/`PyMuPDF` (with page-by-page fallback excluding `REFERENCES`) and split by `PaperChunker` into 500-char sentence-aware overlapping chunks.
2. **Hybrid Scoring:** $S(q, d) = \min(1.0, 0.55\,\text{sim}_{\text{tfidf}}(q, d) + 0.45\,\text{BM25}_{\text{norm}}(q, d) + 0.12\,|q \cap \text{sec}(d)|)$.
3. **Evidence-Constrained Generation:** `EvidenceConstrainedGenerator` emits atomic claims (`AtomicClaimRecord`) strictly from chunks with $S(q, d) \ge 0.08$, abstaining when absent.
4. **Verification & Recovery:** `ClaimVerifier` classifies claims into `SUPPORTED` ($\ge 0.65$), `PARTIALLY_SUPPORTED` ($\ge 0.28$ or $\ge 2$ matched tokens at $\text{ov} \ge 0.30$), `UNSUPPORTED`, or `CONTRADICTED`. `EvidenceRecoveryEngine` re-queries full-paper chunks for rejected/partial non-contradicted claims and re-verifies before retention.
5. **Confidence Gate:** `ConfidenceFilter` computes $\text{SupportScore} = \min(1.0, 0.35\min(1, 1.5 r_{\max}) + 0.45\,\text{cov} + 0.20\,\text{cit\_rate})$ and abstains if $r_{\max} < 0.08$ or $\text{SupportScore} < 0.35$.

## 7. System Architecture
The application comprises a **React 18 + Vite + Tailwind CSS** frontend (`Research Copilot`, `Prompts Framework`, `Benchmark Dashboard`), a **FastAPI + SQLAlchemy** backend (`/api/v1/papers`, `/api/v1/chat`, `/api/v1/prompts`, `/api/v1/benchmarks`), and dual LLM adapters (OpenAI SDK + native Google Gemini `x-goog-api-key`). See `figures_and_tables.md` for architecture and workflow diagrams.

## 8. Experimental Setup
- **100-Paper Development Corpus (`dataset.json`):** Preserved unmodified for baseline reproducibility and 100-paper completeness checks.
- **30-Paper Independent Held-Out Set (420 Questions):** Zero title overlap with `dataset.json`; 7 answerable + 7 adversarial questions per paper (missing datasets, fabricated authors, wrong years, nonexistent results, wrong metrics, contradictions, unrelated queries).
- **Verifier Benchmarks:** 300-claim development set (`100`/`75`/`75`/`50`) and 120-claim unseen test set (`30`/`30`/`30`/`30`) across four disjoint domains.

## 9. Results and Discussion
- **30-Paper (`E9`) Results (Independently Verified):** `0.49%` raw hallucination (`1/205`), `0.0%` final delivered hallucination (`0/205`), `100.0%` factual accuracy, `100.0%` citation precision, `100.0%` schema adherence, `98.57%` answer completeness, and `100.0%` adversarial abstention accuracy. The `51.43%` overall abstention rate reflects the `50.0%` adversarial split (`210/420`) plus `1.43%` (`6/420`) low-retrieval answerable queries.
- **Verifier Benchmarks:** `96.15%` precision / `100.0%` recall on 300 dev claims; `100.0%` precision (`FP=0`) / `91.67%` recall (`FN=5`) on 120 unseen test claims. The `5` unseen false negatives stem from `"instead of"` lexical substitutions (`3` cases) and subject–object comparative inversions (`2` cases).
- **Live 7-Way Gemini Benchmark (Verified with Limitations):** `56.4%` accuracy, `100.0%` citation accuracy, `100.0%` schema adherence, `100.0%` abstention accuracy, and `10.64%` token-level novelty (vs. `48.67%` Zero-Shot, `p = 0.000001`).

## 10. Ablation Study (`E1`–`E9`)
See Table I in `figures_and_tables.md`: `E1`–`E4` yield `65.25%` raw/final hallucination; `E5` (RAG Only) yields `64.62%`; `E6` (RAG + Structured) drops raw hallucination to `0.49%`; `E7` (RAG + Claim Ver.) filters `525/715` claims (`0.0%` final, `94.29%` completeness); `E8` achieves `0.49%` raw / `0.0%` final; and `E9` adds `EvidenceRecoveryEngine` + `ConfidenceFilter` (`1` claim recovered, `205/205` delivered, `98.57%` completeness).

## 11. Statistical Analysis
Paper-level clustered paired t-tests (`N = 30` papers, `df = 29`, `t_crit = 2.045`) confirm `E9` significantly reduces hallucination vs. `E1` (`mean diff = -65.207%`, `SD = 2.165`, `95% CI = [-66.015, -64.398]`, `t = -165.0`, `p = 1e-12`, `dz = -30.125`) and vs. `E5` (`mean diff = -63.795%`, `SD = 14.134`, `95% CI = [-69.072, -58.518]`, `t = -24.721`, `p = 1e-12`, `dz = -4.513`).

## 12. Limitations and Threats to Validity
1. **Deterministic vs. Live LLM Scale:** The 30-paper `E1`–`E9` ablation used deterministic `EvidenceConstrainedGenerator` and baseline generators; a live 30-paper Gemini `E1`–`E9` run (`3,780` calls) requires higher API quota (`Requires Additional Experiments`).
2. **Heuristic Verifier Recall (`91.67%` unseen):** Bag-of-words overlap cannot capture `"instead of"` substitutions or comparative subject–object inversions without NLI.
3. **Human Inter-Annotator Study:** Multi-annotator Cohen's kappa evaluation remains future work.

## 13. Conclusion and Future Work
Integrating paper-scoped Hybrid TF-IDF + BM25 RAG, schema-validated structured prompting, claim-level verification, evidence recovery, and deterministic abstention reduces raw hallucination to **0.49%** and final delivered hallucination to **0.0%** with **98.57%** completeness on 420 held-out questions. Future work will integrate neural NLI cross-encoders for comparative inversion detection, execute full-quota live LLM `E1`–`E9` runs, and complete a 2-annotator Cohen's kappa study.

## 14. References
[1] A. Vaswani et al., "Attention Is All You Need," in *Proc. NeurIPS*, vol. 30, 2017.
[2] T. B. Brown et al., "Language Models are Few-Shot Learners," in *Proc. NeurIPS*, vol. 33, pp. 1877–1901, 2020.
[3] J. Wei et al., "Chain-of-Thought Prompting Elicits Reasoning in Large Language Models," in *Proc. NeurIPS*, vol. 35, pp. 24824–24837, 2022.
[4] Z. Ji et al., "Survey of Hallucination in Natural Language Generation," *ACM Comput. Surv.*, vol. 55, no. 12, pp. 1–38, 2023.
[5] P. Lewis et al., "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks," in *Proc. NeurIPS*, vol. 33, pp. 9459–9474, 2020.
[6] G. Salton and C. Buckley, "Term-Weighting Approaches in Automatic Text Retrieval," *Inf. Process. Manag.*, vol. 24, no. 5, pp. 513–523, 1988.
[7] S. Robertson and H. Zaragoza, "The Probabilistic Relevance Framework: BM25 and Beyond," *Found. Trends Inf. Retr.*, vol. 3, no. 4, pp. 333–389, 2009.
[8] J. Thorne et al., "FEVER: A Large-Scale Dataset for Fact Extraction and VERification," in *Proc. NAACL-HLT*, pp. 809–819, 2018.
[9] S. Min et al., "FActScore: Fine-grained Atomic Evaluation of Factual Precision in Long Form Text Generation," in *Proc. EMNLP*, pp. 12076–12100, 2023.
[10] P. Manakul et al., "SelfCheckGPT: Zero-Resource Black-Box Hallucination Detection for Generative Large Language Models," in *Proc. EMNLP*, pp. 9004–9017, 2023.
[11] L. Gao et al., "RARR: Researching and Revising What Language Models Say, Using Language Models," in *Proc. ACL*, pp. 16477–16508, 2023.
[12] A. Kamath et al., "Selective Question Answering under Domain Shift," in *Proc. ACL*, pp. 5684–5696, 2020.
