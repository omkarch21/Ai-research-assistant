# Figures and Tables

## Figure 1: System Architecture
```mermaid
flowchart TD
    UI["React 18 + Vite Frontend (Research Copilot, Prompts Framework, Benchmark Dashboard)"] --> API["FastAPI Backend (/api/v1/*)"]
    API --> PDF["PDF Engine (pdfplumber / pypdf / PyMuPDF)"]
    PDF --> CHUNK["PaperChunker (500-char overlapping chunks, page-tracked)"]
    CHUNK --> VS["PaperVectorStore (Paper-Scoped Hybrid TF-IDF + BM25 + Section Boost)"]
    API --> PM["PromptManager (9 v2.1.0 BaseStructuredPrompt Classes)"]
    VS --> GEN["EvidenceConstrainedGenerator / LLM (Gemini / OpenAI)"]
    PM --> GEN
    GEN --> CV["ClaimVerifier + CitationVerifier"]
    CV --> REC["EvidenceRecoveryEngine (Full-Paper Re-Search & Regeneration)"]
    REC --> CF["ConfidenceFilter & Abstention Gate"]
    CF --> CT["ClaimTracker (Raw + Final Lineage Audit)"]
```

## Figure 2: End-to-End Verification & Recovery Workflow
```mermaid
flowchart LR
    Q["User Query"] --> R["Hybrid Retrieval (top_k=4)"]
    R --> G["Evidence-Constrained Generation"]
    G --> V["ClaimVerifier & CitationVerifier"]
    V -- "SUPPORTED" --> CF["ConfidenceFilter"]
    V -- "PARTIAL / UNSUPPORTED" --> ER["EvidenceRecoveryEngine"]
    ER -- "Re-verified SUPPORTED" --> CF
    ER -- "Unrecoverable / CONTRADICTED" --> AB["Abstain / Filter"]
    CF -- "SupportScore >= 0.35" --> ANS["Delivered Verified Answer + Citations"]
    CF -- "SupportScore < 0.35" --> AB
```

## Table I: E1–E9 Ablation Comparison (30 Independent Papers, 420 Questions)
| Experiment | Raw Claims | Rec. | Filt. | Final Claims | Raw Halluc (%) | Final Halluc (%) | Factual Acc (%) | Citation Prec (%) | Schema (%) | Completeness (%) | Abstention (%) | Adv. Abst. Acc (%) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| E1: Zero-Shot | 590 | 0 | 0 | 590 | 65.25 | 65.25 | 28.64 | 50.0 | 0.0 | 50.0 | 0.0 | 0.0 |
| E2: Basic Prompting | 590 | 0 | 0 | 590 | 65.25 | 65.25 | 28.64 | 50.0 | 0.0 | 50.0 | 0.0 | 0.0 |
| E3: Few-Shot Prompting | 590 | 0 | 0 | 590 | 65.25 | 65.25 | 28.64 | 50.0 | 0.0 | 50.0 | 0.0 | 0.0 |
| E4: Chain-of-Thought | 590 | 0 | 0 | 590 | 65.25 | 65.25 | 28.64 | 50.0 | 0.0 | 50.0 | 0.0 | 0.0 |
| E5: RAG Only | 715 | 0 | 0 | 715 | 64.62 | 64.62 | 26.57 | 100.0 | 0.0 | 50.0 | 0.0 | 0.0 |
| E6: RAG + Structured | 205 | 0 | 0 | 205 | 0.49 | 0.49 | 99.51 | 100.0 | 100.0 | 98.57 | 51.43 | 100.0 |
| E7: RAG + Claim Ver. | 715 | 0 | 525 | 190 | 64.62 | 0.00 | 100.0 | 100.0 | 0.0 | 94.29 | 54.76 | 99.05 |
| E8: RAG + Struct + Ver | 205 | 0 | 1 | 204 | 0.49 | 0.00 | 100.0 | 100.0 | 100.0 | 98.57 | 51.43 | 100.0 |
| **E9: Complete Proposed** | **205** | **1** | **1** | **205** | **0.49** | **0.00** | **100.0** | **100.0** | **100.0** | **98.57** | **51.43** | **100.0** |

## Table II: ClaimVerifier Confusion Matrix (120-Claim Unseen Test Set)
| Gold \\ Predicted | SUPPORTED | PARTIALLY_SUPPORTED | UNSUPPORTED | CONTRADICTED |
|---|---:|---:|---:|---:|
| SUPPORTED (30) | 28 | 2 | 0 | 0 |
| PARTIALLY_SUPPORTED (30) | 5 | 25 | 0 | 0 |
| UNSUPPORTED (30) | 0 | 0 | 30 | 0 |
| CONTRADICTED (30) | 0 | 5 | 0 | 25 |

## Table III: Clustered Statistical Comparison (`N = 30` Papers, `df = 29`)
| Comparison | Mean Diff (%) | SD Diff | 95% CI | `t`-stat | `p`-value | Cohen's `dz` |
|---|---:|---:|---|---:|---:|---:|
| `E9` vs. `E1` (Zero-Shot) | -65.207 | 2.165 | [-66.015, -64.398] | -165.000 | 1e-12 | -30.125 |
| `E9` vs. `E5` (RAG Only) | -63.795 | 14.134 | [-69.072, -58.518] | -24.721 | 1e-12 | -4.513 |
