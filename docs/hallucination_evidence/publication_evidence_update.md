# Publication Evidence Update

- **Architecture:** Integrated `PaperChunker`, `PaperVectorStore`, `AntiHallucinationPromptBuilder`, `ClaimVerifier`, `CitationVerifier`, `ConfidenceFilter`, and `StructuredOutputValidator`.
- **Reproducibility:** Evaluated across all 100 papers in `dataset.json` (SHA-256 verified).
- **Live Gemini Observation (N=5):** `Proposed` achieved `100.0%` Schema Adherence, `100.0%` Structural Reliability, and `0.3254` F1.
- **Limitations:** Heuristic/lexical claim verification cannot replace full NLI/human expert annotation on subtle semantic paraphrases; 2-annotator Cohen's kappa evaluation should accompany final journal submission.
