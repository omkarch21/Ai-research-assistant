# Hallucination & Verification Test Cases

Automated test coverage in `backend/tests/test_module10_hallucination_reduction.py` and `backend/tests/test_phase10_claim_hallucination_suite.py`:

1. Dataset not mentioned in paper -> Abstention triggered.
2. Results absent from abstract -> Abstention triggered.
3. Authors not listed -> Flagged as unsupported.
4. Fabricated DOI / out-of-bounds page -> Rejected by `CitationVerifier`.
5. Unrelated question -> Abstention triggered.
6. Contradictory evidence across sections -> Classified as `CONTRADICTED`.
7. Empty / corrupted PDF -> Graceful recovery + abstention.
8. 12-field Pydantic schema validation -> Enforced via `StructuredOutputValidator`.
