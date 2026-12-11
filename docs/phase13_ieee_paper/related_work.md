# Related Work

## A. Scientific Literature Analysis with LLMs
Transformer-based LLMs [1] have enabled automated summarization, methodology extraction, and question answering over scholarly documents. Prompting paradigms such as zero-shot, few-shot in-context learning [2], and chain-of-thought (CoT) reasoning [3] improve reasoning fluency, but Ji et al. [4] show that generative models remain prone to intrinsic and extrinsic hallucinations—fabricating datasets, quantitative metrics, authors, and bibliographic citations when parametric memory conflicts with or extends beyond source text.

## B. Retrieval-Augmented Generation and Hybrid IR
Lewis et al. [5] introduced Retrieval-Augmented Generation (RAG) to condition generation on non-parametric retrieved passages. Classic lexical sparse retrieval methods—TF-IDF [6] and Okapi BM25 [7]—provide deterministic, interpretable term-frequency and inverse-document-frequency ranking without external embedding servers. However, single-metric retrieval can miss section-level intent or morphological variants, motivating hybrid scoring combined with section-title alignment.

## C. Structured Prompting
Unconstrained free-text prompting frequently breaks downstream JSON schemas and omits required analytical fields. Object-oriented, schema-validated prompt templates (e.g., Pydantic-enforced input/output contracts) standardize extraction across tasks such as executive summarization, methodology deconstruction, dataset auditing, and peer-review synthesis.

## D. Claim-Level Factual Verification and Hallucination Detection
Evaluating long-form generation at the document level obscures localized errors. Thorne et al. [8] formalized claim verification against textual evidence in FEVER, while Min et al. [9] proposed FActScore to decompose responses into atomic facts and measure per-fact precision. SelfCheckGPT [10] detects hallucinations via stochastic sampling consistency, and RARR [11] performs post-hoc attribution and revision. Unlike stochastic multi-sample methods that multiply LLM latency, deterministic claim-level verification against paper-scoped chunks enables fast, reproducible auditing.

## E. Evidence-Based Abstention
Selective prediction and abstention [12] allow systems to decline answering when evidence is insufficient rather than guessing. In scientific QA, distinguishing *directly supported*, *partially supported*, *unsupported*, and *contradicted* claims—and abstaining when retrieval relevance or verified support falls below calibrated thresholds—is critical for preventing fabricated findings.
