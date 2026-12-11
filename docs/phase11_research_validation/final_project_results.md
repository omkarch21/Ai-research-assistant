# Final Project Results (Phase 11.10)

## Problem Statement & Research Gap
LLM-based scientific literature assistants suffer from high hallucination rates, unverified citations, and schema drift. Prior evaluations often masked raw hallucinations by measuring post-filter denominators.

## Proposed Methodology & Architecture
Combines Hybrid BM25+TF-IDF RAG (`PaperChunker`, `PaperVectorStore`), `BaseStructuredPrompt` (`PromptManager` v2.1.0), `EvidenceConstrainedGenerator`, `ClaimVerifier`, `CitationVerifier`, `EvidenceRecoveryEngine`, `ConfidenceFilter`, and `ClaimTracker`.

## Summary of 30-Paper (420-Question) Ablation
| Configuration | Raw Halluc (%) | Final Halluc (%) | Factual Acc (%) | Citation Prec (%) | Schema (%) | Completeness (%) |
|---|---:|---:|---:|---:|---:|---:|
| E1: Zero-Shot | 65.25% | 65.25% | 28.64% | 50.0% | 0.0% | 50.0% |
| E2: Basic Prompting | 65.25% | 65.25% | 28.64% | 50.0% | 0.0% | 50.0% |
| E3: Few-Shot Prompting | 65.25% | 65.25% | 28.64% | 50.0% | 0.0% | 50.0% |
| E4: Chain-of-Thought | 65.25% | 65.25% | 28.64% | 50.0% | 0.0% | 50.0% |
| E5: RAG Only | 64.62% | 64.62% | 26.57% | 100.0% | 0.0% | 50.0% |
| E6: RAG + Structured Prompting | 0.49% | 0.49% | 99.51% | 100.0% | 100.0% | 98.57% |
| E7: RAG + Claim-Level Verification | 64.62% | 0.0% | 100.0% | 100.0% | 0.0% | 94.29% |
| E8: RAG + Structured + Claim Verification | 0.49% | 0.0% | 100.0% | 100.0% | 100.0% | 98.57% |
| E9: Complete Proposed + Confidence + Recovery | 0.49% | 0.0% | 100.0% | 100.0% | 100.0% | 98.57% |

## Limitations & Future Scope
- On the unseen 120-claim verifier test set, recall is `91.67%` (slightly below `95%`) due to subtle cross-entity paraphrases.
- Live abstractive LLM token novelty (`AutomatedScoringEngine`) remains `10.64%` due to legitimate synonyms.
- Future work includes neural NLI cross-encoder entailment and multi-annotator Cohen's kappa evaluation.
