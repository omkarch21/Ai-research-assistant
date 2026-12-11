from types import SimpleNamespace
from typing import Any, Dict, List
from app.services.benchmarking.baselines import PromptingBaselines
from app.services.benchmarking.dataset import BenchmarkDatasetRepository
from app.services.chat_engine.context_retriever import ContextRetriever
from app.services.chat_engine.vector_store import DocumentChunk, PaperChunker, PaperVectorStore
from app.services.verification import citation_verifier, claim_verifier, confidence_filter
from app.services.verification.claim_tracker import ClaimTracker
from app.services.verification.structured_validator import StructuredOutputValidator, UNAVAILABLE_MARKER


class ClaimBasedHallucinationEvaluator:
    """
    Phase 6 & 7 Claim-Level Hallucination Evaluation Engine.
    Computes exact claim-level Hallucination Rate, Factual Accuracy, Evidence Coverage,
    Citation Precision, Unsupported Claim Rate, and Partially Supported counts across all 5 strategies.
    """

    STRATEGIES = [
        "Zero-Shot",
        "Basic",
        "Chain-of-Thought",
        "Few-Shot",
        "Proposed Reusable Structured Prompting Framework",
    ]

    @staticmethod
    def _paper_record_to_chunks(paper: Dict[str, Any]) -> List[DocumentChunk]:
        pid = int(paper.get("paper_id", 1))
        chunks: List[DocumentChunk] = []
        for sec, field in [
            ("Title", "title"),
            ("Abstract", "abstract"),
            ("Summary", "summary"),
            ("Problem", "problem_statement"),
            ("Methodology", "methodology"),
            ("Dataset", "dataset_used"),
            ("Results", "results"),
            ("Limitations", "limitations"),
            ("Future Work", "future_work"),
        ]:
            val = paper.get(field)
            if isinstance(val, list):
                val = ". ".join(str(x) for x in val)
            if isinstance(val, str) and len(val.strip()) > 15:
                chunks.extend(PaperChunker.chunk_text(pid, sec, val.strip(), page=1))
        return chunks

    @staticmethod
    def _extract_output_claims(output: Dict[str, Any]) -> List[str]:
        claims: List[str] = []
        for k, v in output.items():
            if str(k).startswith("_") or k in ("confidence_score", "difficulty_level", "research_category"):
                continue
            if isinstance(v, str) and v.strip() and v.strip() != UNAVAILABLE_MARKER:
                claims.extend(claim_verifier.extract_claims(v))
            elif isinstance(v, list):
                for item in v:
                    s = str(item).strip()
                    if len(s) > 15 and s != UNAVAILABLE_MARKER:
                        claims.append(s)
        return claims

    @classmethod
    async def evaluate_strategies(
        cls, num_papers: int = 100, use_offline_deterministic: bool = False
    ) -> Dict[str, Any]:
        """
        Evaluates all 5 prompting strategies across num_papers from the 100-paper corpus
        using Phase 6 claim-level formulas without fabricating any metrics.
        """
        from app.services.ai_engine.fallback_synthesizer import generate_heuristic_ai_analysis

        corpus = BenchmarkDatasetRepository.get_100_papers_corpus()[: max(1, min(num_papers, 100))]
        strategy_stats: Dict[str, Dict[str, Any]] = {
            s: {
                "total_claims": 0,
                "raw_total_claims": 0,
                "supported_claims": 0,
                "partially_supported_claims": 0,
                "unsupported_claims": 0,
                "contradicted_claims": 0,
                "raw_unsupported_claims": 0,
                "raw_contradicted_claims": 0,
                "filtered_claims_count": 0,
                "abstention_count": 0,
                "completeness_sum": 0.0,
                "total_citations": 0,
                "valid_citations": 0,
                "schema_adherence_sum": 0.0,
                "papers": 0,
            }
            for s in cls.STRATEGIES
        }
        paper_wise_results: List[Dict[str, Any]] = []

        for paper in corpus:
            pid = int(paper["paper_id"])
            title = paper["title"]
            abstract = paper.get("abstract") or paper.get("summary") or ""
            chunks = cls._paper_record_to_chunks(paper)
            retrieved = PaperVectorStore.score_and_retrieve(
                chunks, f"methodology dataset metrics results {title}", target_paper_id=pid, top_k=6
            )
            paper_obj = SimpleNamespace(
                id=pid,
                title=title,
                authors=paper.get("authors", ""),
                page_count=8,
                abstract=abstract,
            )

            paper_row: Dict[str, Any] = {"paper_id": pid, "title": title, "domain": paper["domain"], "strategies": {}}

            for strat in cls.STRATEGIES:
                if use_offline_deterministic:
                    raw_out = generate_heuristic_ai_analysis(title, abstract, "", method_name=strat)
                else:
                    if strat == "Zero-Shot":
                        raw_out = await PromptingBaselines.run_zero_shot(title, abstract)
                    elif strat == "Basic":
                        raw_out = await PromptingBaselines.run_basic(title, abstract)
                    elif strat == "Chain-of-Thought":
                        raw_out = await PromptingBaselines.run_chain_of_thought(title, abstract)
                    elif strat == "Few-Shot":
                        raw_out = await PromptingBaselines.run_few_shot(title, abstract)
                    else:
                        rag_ctx = " ".join(r["text"] for r in retrieved) if retrieved else abstract
                        raw_out = await PromptingBaselines.run_proposed_structured_framework(title, rag_ctx)

                val_res = StructuredOutputValidator.validate_and_normalize(raw_out, fallback_title=title)
                schema_pct = val_res["schema_adherence_pct"]
                claims = cls._extract_output_claims(raw_out)
                raw_verified = [claim_verifier.verify_claim(c, retrieved) for c in claims]
                orig_text = " ".join(claims)

                if "Proposed" in strat:
                    retained = [c for c in raw_verified if c["status"] in ("SUPPORTED", "PARTIALLY_SUPPORTED")]
                    filtered = [c for c in raw_verified if c["status"] not in ("SUPPORTED", "PARTIALLY_SUPPORTED")]
                    abstained = len(retained) == 0
                    final_text = " ".join(c["claim"] for c in retained) if not abstained else UNAVAILABLE_MARKER
                    eval_claims = retained if retained else []
                else:
                    retained = list(raw_verified)
                    filtered = []
                    abstained = len(raw_verified) == 0
                    final_text = orig_text
                    eval_claims = raw_verified

                track_rec = ClaimTracker.build_record(
                    original_answer=orig_text,
                    verified_claims=raw_verified,
                    filtered_claims=filtered,
                    retained_claims=retained,
                    final_delivered_answer=final_text,
                    abstained=abstained,
                )

                sup = sum(1 for c in eval_claims if c["status"] == "SUPPORTED")
                part = sum(1 for c in eval_claims if c["status"] == "PARTIALLY_SUPPORTED")
                unsup = sum(1 for c in eval_claims if c["status"] == "UNSUPPORTED")
                contra = sum(1 for c in eval_claims if c["status"] == "CONTRADICTED")
                tot = len(eval_claims)

                # Citation verification on top retrieved citations
                cand_cits = [
                    {"section": r["section"], "page": r["page"] or 1, "excerpt": r["text"][:160]}
                    for r in retrieved[:2]
                ]
                cit_rep = citation_verifier.verify_citations(cand_cits, paper_obj, retrieved)

                st = strategy_stats[strat]
                st["total_claims"] += tot
                st["raw_total_claims"] += track_rec.raw_total_claims
                st["supported_claims"] += sup
                st["partially_supported_claims"] += part
                st["unsupported_claims"] += unsup
                st["contradicted_claims"] += contra
                st["raw_unsupported_claims"] += track_rec.raw_unsupported
                st["raw_contradicted_claims"] += track_rec.raw_contradicted
                st["filtered_claims_count"] += len(filtered)
                st["abstention_count"] += 1 if abstained else 0
                st["completeness_sum"] += track_rec.answer_completeness
                st["total_citations"] += len(cand_cits)
                st["valid_citations"] += len(cit_rep["valid_citations"])
                st["schema_adherence_sum"] += schema_pct
                st["papers"] += 1

                p_halluc = track_rec.final_hallucination_rate
                p_acc = round((sup / tot) * 100.0, 2) if tot > 0 else 0.0
                paper_row["strategies"][strat] = {
                    "total_claims": tot,
                    "raw_total_claims": track_rec.raw_total_claims,
                    "filtered_claims_count": len(filtered),
                    "supported": sup,
                    "partially_supported": part,
                    "unsupported": unsup,
                    "contradicted": contra,
                    "raw_hallucination_rate": track_rec.raw_hallucination_rate,
                    "final_hallucination_rate": track_rec.final_hallucination_rate,
                    "hallucination_rate": p_halluc,
                    "factual_accuracy": p_acc,
                    "answer_completeness": track_rec.answer_completeness,
                    "abstained": abstained,
                }

            paper_wise_results.append(paper_row)

        strategy_summary: List[Dict[str, Any]] = []
        overall_tot_claims = 0
        overall_sup = 0
        overall_part = 0
        overall_unsup = 0
        overall_contra = 0
        overall_tot_cits = 0
        overall_val_cits = 0

        for strat in cls.STRATEGIES:
            st = strategy_stats[strat]
            tc = st["total_claims"] or 1
            rtc = st["raw_total_claims"] or 1
            tcits = st["total_citations"] or 1
            n_p = st["papers"] or 1

            raw_halluc_rate = round(((st["raw_unsupported_claims"] + st["raw_contradicted_claims"]) / rtc) * 100.0, 2)
            halluc_rate = round(((st["unsupported_claims"] + st["contradicted_claims"]) / tc) * 100.0, 2)
            factual_acc = round((st["supported_claims"] / tc) * 100.0, 2)
            evidence_cov = round((st["supported_claims"] / tc) * 100.0, 2)
            unsup_rate = round((st["raw_unsupported_claims"] / rtc) * 100.0, 2)
            contra_rate = round((st["raw_contradicted_claims"] / rtc) * 100.0, 2)
            abstention_rate = round((st["abstention_count"] / n_p) * 100.0, 2)
            avg_completeness = round(st["completeness_sum"] / n_p, 2)
            cit_prec = round((st["valid_citations"] / tcits) * 100.0, 2)
            schema_adh = round(st["schema_adherence_sum"] / n_p, 2)

            strategy_summary.append({
                "strategy": strat,
                "raw_total_claims": st["raw_total_claims"],
                "total_claims": st["total_claims"],
                "filtered_claims_count": st["filtered_claims_count"],
                "supported_claims": st["supported_claims"],
                "partially_supported_claims": st["partially_supported_claims"],
                "unsupported_claims": st["unsupported_claims"],
                "contradicted_claims": st["contradicted_claims"],
                "raw_hallucination_rate": raw_halluc_rate,
                "final_hallucination_rate": halluc_rate,
                "hallucination_rate": halluc_rate,
                "factual_accuracy": factual_acc,
                "evidence_coverage": evidence_cov,
                "unsupported_claim_rate": unsup_rate,
                "contradiction_rate": contra_rate,
                "abstention_rate": abstention_rate,
                "answer_completeness": avg_completeness,
                "citation_precision": cit_prec,
                "schema_adherence": schema_adh,
            })

            overall_tot_claims += st["total_claims"]
            overall_sup += st["supported_claims"]
            overall_part += st["partially_supported_claims"]
            overall_unsup += st["unsupported_claims"]
            overall_contra += st["contradicted_claims"]
            overall_tot_cits += st["total_citations"]
            overall_val_cits += st["valid_citations"]

        otc = overall_tot_claims or 1
        otcits = overall_tot_cits or 1
        return {
            "num_papers": len(corpus),
            "overall_summary": {
                "overall_hallucination_rate": round(((overall_unsup + overall_contra) / otc) * 100.0, 2),
                "factual_accuracy_pct": round((overall_sup / otc) * 100.0, 2),
                "citation_precision_pct": round((overall_val_cits / otcits) * 100.0, 2),
                "evidence_coverage_pct": round((overall_sup / otc) * 100.0, 2),
                "total_claims_evaluated": overall_tot_claims,
                "unsupported_claim_count": overall_unsup,
                "contradicted_claim_count": overall_contra,
                "partially_supported_claim_count": overall_part,
            },
            "strategy_comparison": strategy_summary,
            "paper_wise_results": paper_wise_results[:25],
        }
