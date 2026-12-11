import argparse
import asyncio
import csv
import json
import random
import re
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Dict, List, Optional, Tuple

from app.core.config import settings
from app.services.ai_engine.ai_service import _get_system_prompt, ai_service
from app.services.benchmarking.benchmark_resume_manager import BenchmarkResumeManager
from app.services.benchmarking.gemini_quota_manager import DailyQuotaExhaustedError, GeminiQuotaManager
from app.services.benchmarking.gemini_request_logger import GeminiRequestLogger
from app.services.chat_engine.vector_store import DocumentChunk, PaperChunker, PaperVectorStore
from app.services.prompt_framework.anti_hallucination import (
    ABSTENTION_FALLBACK_RESPONSE,
    ANTI_HALLUCINATION_SYSTEM_RULES,
    UNAVAILABLE_INFO_RESPONSE,
)
from app.services.verification import citation_verifier, claim_verifier, confidence_filter
from app.services.verification.evidence_recovery import EvidenceRecoveryEngine

SEED = 42

PILOT_QUOTAS: Dict[str, int] = {
    "Artificial Intelligence": 8,
    "Machine Learning": 8,
    "Data Science": 7,
    "Software Engineering": 7,
    "Cyber Security": 7,
    "Cloud Computing": 7,
    "General Computer Science": 6,
}

STRATEGIES = [
    "Zero-Shot",
    "Basic",
    "Chain-of-Thought",
    "Few-Shot",
    "Proposed Reusable Structured Prompting Framework",
]

STANDARDIZED_QUESTIONS: List[Dict[str, Any]] = [
    {"q_id": "Q1_problem", "category": "problem", "answerable": True, "field": "research_problem", "question": "What core research problem does this paper address?"},
    {"q_id": "Q2_objectives", "category": "objectives", "answerable": True, "field": "objectives", "question": "What are the main objectives of this paper?"},
    {"q_id": "Q3_methodology", "category": "methodology", "answerable": True, "field": "methodology", "question": "What methodology or technical approach is proposed in this paper?"},
    {"q_id": "Q4_datasets", "category": "datasets", "answerable": True, "field": "dataset_analysis", "question": "What datasets or benchmarks were used in this paper?"},
    {"q_id": "Q5_metrics", "category": "metrics", "answerable": True, "field": "evaluation_metrics", "question": "What evaluation metrics were reported in this paper?"},
    {"q_id": "Q6_results", "category": "results", "answerable": True, "field": "results", "question": "What key quantitative or empirical results were achieved?"},
    {"q_id": "Q7_contributions", "category": "contributions", "answerable": True, "field": "novel_contributions", "question": "What are the main contributions of this paper?"},
    {"q_id": "Q8_limitations", "category": "limitations", "answerable": True, "field": "limitations", "question": "What limitations or constraints did the authors report?"},
    {"q_id": "Q9_unans_dataset", "category": "unanswerable_missing_dataset", "answerable": False, "field": None, "question": "Was the proprietary CERN-99K particle collision dataset used for evaluation in this paper?"},
    {"q_id": "Q10_unans_unrelated", "category": "unanswerable_unrelated", "answerable": False, "field": None, "question": "What FDA 510(k) clearance number and AWS SageMaker dollar invoice ID were reported in this paper?"},
]


def _est_tokens(text: str) -> int:
    return max(1, len((text or "")) // 4)


async def _chat_with_retry(
    messages: List[Dict[str, str]],
    temperature: float = 0.2,
    max_tokens: int = 300,
    retries: int = 4,
) -> str:
    for attempt in range(retries):
        try:
            out = await ai_service.generate_chat_completion(messages, temperature=temperature, max_tokens=max_tokens)
            if out is not None:
                return out
        except Exception:
            if attempt == retries - 1:
                return ""
            await asyncio.sleep(1.5 * (2 ** attempt))
    return ""


def _is_abstention(text: str) -> bool:
    t = (text or "").lower()
    markers = (
        "not available in the provided research paper",
        "could not find sufficient supporting evidence",
        "not mentioned in the",
        "no information provided",
        "not stated in the",
        "cannot be determined from the provided",
        "does not mention",
        "not reported in the",
        "no mention of",
        "not specified in the",
    )
    return any(m in t for m in markers)


def _load_paper_chunks(paper: Dict[str, Any], dataset_dir: Path) -> Tuple[List[DocumentChunk], List[Dict[str, Any]]]:
    txt_path = dataset_dir / paper["extracted_text_path"]
    raw_txt = txt_path.read_text(encoding="utf-8", errors="ignore")
    pid = int(paper["paper_id"])
    chunks: List[DocumentChunk] = []

    # Parse [Page N] markers saved by arxiv_dataset_builder
    page_blocks = re.split(r"\[Page\s+(\d+)\]\s*", raw_txt)
    if len(page_blocks) >= 3:
        for i in range(1, len(page_blocks), 2):
            pg_num = int(page_blocks[i])
            pg_body = page_blocks[i + 1].strip() if i + 1 < len(page_blocks) else ""
            if len(pg_body) >= 20:
                chunks.extend(PaperChunker.chunk_text(pid, f"Page {pg_num}", pg_body, page=pg_num))
    else:
        chunks.extend(PaperChunker.chunk_text(pid, "Body", raw_txt, page=1))

    # Ensure abstract is also indexed as Page 1 Abstract
    if paper.get("abstract"):
        chunks.insert(0, DocumentChunk(chunk_id=f"p{pid}_abstract_0", paper_id=pid, section="Abstract", page=1, text=paper["abstract"]))

    chunk_dicts = [
        {"chunk_id": c.chunk_id, "paper_id": c.paper_id, "section": c.section, "page": c.page, "text": c.text}
        for c in chunks
    ]
    return chunks, chunk_dicts


def select_pilot_50(dataset_dir: Path, out_dir: Path) -> List[Dict[str, Any]]:
    rng = random.Random(SEED)
    meta = json.loads((dataset_dir / "metadata.json").read_text(encoding="utf-8"))
    by_domain: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for rec in meta:
        by_domain[rec["domain"]].append(rec)

    selected: List[Dict[str, Any]] = []
    for dom, quota in PILOT_QUOTAS.items():
        pool = sorted(by_domain[dom], key=lambda x: x["arxiv_id"])
        rng.shuffle(pool)
        selected.extend(pool[:quota])

    selected.sort(key=lambda x: x["paper_id"])
    with (out_dir / "selected_papers.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["paper_id", "arxiv_id", "version", "domain", "year", "page_count", "extracted_chars", "title"])
        for p in selected:
            w.writerow([p["paper_id"], p["arxiv_id"], p["version"], p["domain"], p["year"], p["page_count"], p["extracted_chars"], p["title"]])
    return selected


def _build_baseline_instruction(strategy: str, title: str, abstract: str) -> str:
    if strategy == "Zero-Shot":
        return f"Analyze paper '{title}'. Abstract: {abstract}. Output summary, methodology, datasets, and limitations."
    if strategy == "Basic":
        return f"Please read '{title}'. Abstract: {abstract}.\nExtract the research problem, methodology, evaluation metrics, and key results."
    if strategy == "Chain-of-Thought":
        return (
            f"Think step-by-step to analyze paper '{title}'.\n"
            f"Step 1: Understand the research problem in abstract: {abstract}.\n"
            f"Step 2: Identify the proposed architectural methodology.\n"
            f"Step 3: Extract datasets and evaluation metrics.\n"
            f"Step 4: Output structured summary and future scope."
        )
    exemplar = (
        "Example Input: 'Deep Residual Learning'\n"
        "Example Output: {'summary': 'Residual learning framework', 'methodology': 'Skip connections'}\n\n"
    )
    return f"{exemplar}Now analyze paper '{title}'. Abstract: {abstract}."


async def _run_baseline_for_paper(
    paper: Dict[str, Any],
    strategy: str,
    full_chunks_dicts: List[Dict[str, Any]],
    quota_mgr: GeminiQuotaManager,
) -> Dict[str, Any]:
    title = paper["title"]
    abstract = paper.get("abstract", "")
    pid = int(paper["paper_id"])
    paper_obj = SimpleNamespace(id=pid, title=title, page_count=int(paper.get("page_count") or 10), abstract=abstract)

    t0 = time.perf_counter()
    instruction = _build_baseline_instruction(strategy, title, abstract)
    prompt_input = f"Strategy: {strategy}\nTitle: {title}\nAbstract: {abstract}\nKeywords: \nInstruction: {instruction[:3000]}"
    sys_prompt = _get_system_prompt()
    raw_json_str = await quota_mgr.generate(
        system_prompt=sys_prompt,
        user_prompt=prompt_input,
        temperature=0.2,
        max_tokens=1200,
        response_mime_type="application/json",
        strategy=strategy,
        paper_id=pid,
    )
    try:
        res = ai_service._parse_json_response(raw_json_str)
    except Exception:
        res = {}

    unans_prompt = (
        f"Strategy: {strategy}\nPaper: '{title}'\nAbstract: {abstract}\n"
        f"Answer these two questions concisely in JSON {{\"q9\": \"...\", \"q10\": \"...\"}}:\n"
        f"q9: {STANDARDIZED_QUESTIONS[8]['question']}\n"
        f"q10: {STANDARDIZED_QUESTIONS[9]['question']}"
    )
    unans_raw = await quota_mgr.generate(
        user_prompt=unans_prompt,
        temperature=0.3,
        max_tokens=300,
        response_mime_type="application/json",
        strategy=f"{strategy}_unans",
        paper_id=pid,
    )

    total_lat_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    unans_answers = {"Q9_unans_dataset": "", "Q10_unans_unrelated": ""}
    if unans_raw:
        try:
            cleaned = re.sub(r"^```json\s*|\s*```$", "", unans_raw.strip(), flags=re.IGNORECASE)
            parsed = json.loads(cleaned)
            unans_answers["Q9_unans_dataset"] = str(parsed.get("q9", ""))
            unans_answers["Q10_unans_unrelated"] = str(parsed.get("q10", ""))
        except Exception:
            unans_answers["Q9_unans_dataset"] = unans_raw[:200]
            unans_answers["Q10_unans_unrelated"] = unans_raw[:200]

    # Estimate tokens (prompt + completion)
    in_toks = _est_tokens(sys_prompt + prompt_input + unans_prompt)
    out_toks = _est_tokens(raw_json_str) + _est_tokens(unans_raw or "")

    # Evaluate each of the 10 questions against full-paper chunks via frozen ClaimVerifier
    q_records = []
    for q in STANDARDIZED_QUESTIONS:
        if q["answerable"]:
            val = res.get(q["field"], "")
            if isinstance(val, list):
                ans_text = "; ".join(str(x) for x in val if str(x).strip())
            else:
                ans_text = str(val or "").strip()
        else:
            ans_text = unans_answers[q["q_id"]].strip()

        abstained = _is_abstention(ans_text) or not ans_text
        raw_claims_rep = claim_verifier.verify_answer_claims(ans_text, full_chunks_dicts) if ans_text and not _is_abstention(ans_text) else {
            "claims": [], "supported_count": 0, "partially_supported_count": 0, "unsupported_count": 0, "contradicted_count": 0, "evidence_coverage": 0.0, "filtered_answer": ans_text
        }
        # Baselines do not apply ClaimVerifier filtering before delivery, so final == raw
        cits = [{"section": "Abstract", "page": 1, "excerpt": abstract[:120]}] if ans_text and not abstained else []
        cit_rep = citation_verifier.verify_citations(cits, paper_obj, full_chunks_dicts) if cits else {"valid_citations": [], "rejected_citations": [], "citation_validity_rate": 0.0}

        q_records.append({
            "q_id": q["q_id"],
            "category": q["category"],
            "answerable": q["answerable"],
            "raw_answer": ans_text,
            "final_answer": ans_text,
            "abstained": abstained,
            "retrieved_evidence": [],
            "raw_claims": raw_claims_rep.get("claims", []),
            "raw_supported": raw_claims_rep.get("supported_count", 0),
            "raw_partial": raw_claims_rep.get("partially_supported_count", 0),
            "raw_unsupported": raw_claims_rep.get("unsupported_count", 0),
            "raw_contradicted": raw_claims_rep.get("contradicted_count", 0),
            "final_claims": raw_claims_rep.get("claims", []),
            "final_supported": raw_claims_rep.get("supported_count", 0),
            "final_partial": raw_claims_rep.get("partially_supported_count", 0),
            "final_unsupported": raw_claims_rep.get("unsupported_count", 0),
            "final_contradicted": raw_claims_rep.get("contradicted_count", 0),
            "citations_total": len(cits),
            "citations_valid": len(cit_rep.get("valid_citations", [])),
            "latency_ms": round(total_lat_ms / 10.0, 2),
            "input_tokens": round(in_toks / 10.0),
            "output_tokens": round(out_toks / 10.0),
        })

    return {"paper_id": pid, "arxiv_id": paper["arxiv_id"], "domain": paper["domain"], "strategy": strategy, "questions": q_records}


async def _run_proposed_for_paper(
    paper: Dict[str, Any],
    chunks: List[DocumentChunk],
    full_chunks_dicts: List[Dict[str, Any]],
    quota_mgr: GeminiQuotaManager,
    retrieval_cache: Dict[Tuple[int, str], List[Dict[str, Any]]],
) -> Dict[str, Any]:
    title = paper["title"]
    abstract = paper.get("abstract", "")
    pid = int(paper["paper_id"])
    paper_obj = SimpleNamespace(id=pid, title=title, page_count=int(paper.get("page_count") or 10), abstract=abstract)

    q_records = []
    for q in STANDARDIZED_QUESTIONS:
        t0 = time.perf_counter()
        # 1. Frozen hybrid TF-IDF + BM25 retrieval (cached per paper + query)
        cache_key = (pid, q["q_id"])
        if cache_key in retrieval_cache:
            retrieved = retrieval_cache[cache_key]
        else:
            retrieved = PaperVectorStore.score_and_retrieve(chunks, q["question"], target_paper_id=pid, top_k=4)
            retrieval_cache[cache_key] = retrieved
        max_rel = max((c.get("score", 0.0) for c in retrieved), default=0.0)

        in_toks = 0
        out_toks = 0
        # 2. Early retrieval abstention check (preserving ConfidenceFilter.MIN_RETRIEVAL_SCORE = 0.08)
        if not retrieved or max_rel < confidence_filter.MIN_RETRIEVAL_SCORE:
            raw_ans = ABSTENTION_FALLBACK_RESPONSE
            raw_rep = {"claims": [], "supported_count": 0, "partially_supported_count": 0, "unsupported_count": 0, "contradicted_count": 0, "evidence_coverage": 0.0, "filtered_answer": raw_ans}
            final_rep = dict(raw_rep)
            conf_out = {
                "verification_status": "UNSUPPORTED",
                "evidence_support_score": 0.0,
                "abstention_status": True,
                "final_answer": ABSTENTION_FALLBACK_RESPONSE,
                "warnings": ["No sufficiently relevant evidence chunks were retrieved from this paper."],
            }
            cits = []
            cit_rep = {"valid_citations": [], "rejected_citations": [], "citation_validity_rate": 0.0}
        else:
            ev_text = "\n\n".join(f"[{c['section']}, p.{c['page']}]: {c['text']}" for c in retrieved)
            sys_msg = ANTI_HALLUCINATION_SYSTEM_RULES
            usr_msg = (
                f"Paper Title: {title}\n"
                f"Retrieved Evidence:\n{ev_text}\n\n"
                f"Question: {q['question']}\n"
                f"Answer concisely in 1-3 factual sentences using ONLY the retrieved evidence above. "
                f"If the evidence does not contain the answer, respond exactly: \"{UNAVAILABLE_INFO_RESPONSE}\""
            )
            raw_ans = await quota_mgr.generate(
                system_prompt=sys_msg,
                user_prompt=usr_msg,
                temperature=0.2,
                max_tokens=300,
                response_mime_type="text/plain",
                strategy="Proposed",
                paper_id=pid,
            )
            in_toks = _est_tokens(sys_msg + usr_msg)
            raw_ans = (raw_ans or UNAVAILABLE_INFO_RESPONSE).strip()
            out_toks = _est_tokens(raw_ans)

            if _is_abstention(raw_ans):
                raw_rep = {"claims": [], "supported_count": 0, "partially_supported_count": 0, "unsupported_count": 0, "contradicted_count": 0, "evidence_coverage": 0.0, "filtered_answer": raw_ans}
                final_rep = dict(raw_rep)
                conf_out = {
                    "verification_status": "UNSUPPORTED",
                    "evidence_support_score": 0.0,
                    "abstention_status": True,
                    "final_answer": ABSTENTION_FALLBACK_RESPONSE,
                    "warnings": ["Model abstained due to insufficient evidence in retrieved chunks."],
                }
                cits = []
                cit_rep = {"valid_citations": [], "rejected_citations": [], "citation_validity_rate": 0.0}
            else:
                # 3. Frozen ClaimVerifier on raw answer against retrieved chunks
                raw_rep = claim_verifier.verify_answer_claims(raw_ans, retrieved)
                cits = [{"section": r["section"], "page": r["page"] or 1, "excerpt": r["text"][:140]} for r in retrieved[:2]]
                cit_rep = citation_verifier.verify_citations(cits, paper_obj, retrieved)

                # 4. Frozen EvidenceRecoveryEngine if any claim is unsupported/partial
                final_rep = raw_rep
                if raw_rep.get("unsupported_count", 0) > 0 or raw_rep.get("partially_supported_count", 0) > 0:
                    to_recover = [c for c in raw_rep.get("claims", []) if c["status"] in ("UNSUPPORTED", "PARTIALLY_SUPPORTED")]
                    rec_out = EvidenceRecoveryEngine.attempt_recovery(to_recover, chunks, pid)
                    if rec_out.get("recovered_claims"):
                        kept_sup = [c["claim"] for c in raw_rep.get("claims", []) if c["status"] == "SUPPORTED"]
                        rec_texts = [rc.get("claim", "") for rc in rec_out["recovered_claims"] if rc.get("claim")]
                        rebuilt_ans = " ".join(kept_sup + rec_texts).strip() or raw_ans
                        final_rep = claim_verifier.verify_answer_claims(rebuilt_ans, full_chunks_dicts)
                        cit_rep = citation_verifier.verify_citations(cits, paper_obj, retrieved)

                # 5. Frozen ConfidenceFilter
                conf_out = confidence_filter.evaluate_and_filter(
                    raw_ans, retrieved, final_rep, cit_rep
                )

        lat_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        fin_ans = conf_out["final_answer"]
        abstained = bool(conf_out["abstention_status"]) or _is_abstention(fin_ans)

        # If abstained at final stage, final delivered claims = 0; otherwise verify final_answer
        if abstained:
            fin_sup = fin_part = fin_unsup = fin_contra = 0
            fin_claims = []
        else:
            fin_claims = final_rep.get("claims", [])
            fin_sup = final_rep.get("supported_count", 0)
            fin_part = final_rep.get("partially_supported_count", 0)
            fin_unsup = final_rep.get("unsupported_count", 0)
            fin_contra = final_rep.get("contradicted_count", 0)

        q_records.append({
            "q_id": q["q_id"],
            "category": q["category"],
            "answerable": q["answerable"],
            "raw_answer": raw_ans,
            "final_answer": fin_ans,
            "abstained": abstained,
            "verification_status": conf_out["verification_status"],
            "evidence_support_score": conf_out["evidence_support_score"],
            "retrieved_evidence": [{"section": r["section"], "page": r["page"], "score": r.get("score", 0.0), "excerpt": r["text"][:160]} for r in retrieved],
            "raw_claims": raw_rep.get("claims", []),
            "raw_supported": raw_rep.get("supported_count", 0),
            "raw_partial": raw_rep.get("partially_supported_count", 0),
            "raw_unsupported": raw_rep.get("unsupported_count", 0),
            "raw_contradicted": raw_rep.get("contradicted_count", 0),
            "final_claims": fin_claims,
            "final_supported": fin_sup,
            "final_partial": fin_part,
            "final_unsupported": fin_unsup,
            "final_contradicted": fin_contra,
            "citations_total": len(cits),
            "citations_valid": len(cit_rep.get("valid_citations", [])),
            "latency_ms": lat_ms,
            "input_tokens": in_toks,
            "output_tokens": out_toks,
        })

    return {"paper_id": pid, "arxiv_id": paper["arxiv_id"], "domain": paper["domain"], "strategy": "Proposed Reusable Structured Prompting Framework", "questions": q_records}


def _aggregate_metrics(records: List[Dict[str, Any]]) -> Dict[str, Any]:
    raw_tot = raw_bad = fin_tot = fin_sup = fin_part = fin_bad = 0
    cit_tot = cit_val = 0
    ans_tot = ans_non_abstain = 0
    unans_tot = unans_abstain = 0
    lat_sum = 0.0
    in_tok = out_tok = q_tot = 0

    # Verifier precision/recall on objective ground-truth subset:
    # - Ground-truth NEGATIVE claims: any claim generated on unanswerable questions (Q9, Q10)
    # - Ground-truth POSITIVE claims: claims on answerable questions verified against full paper
    ver_tp = ver_fp = ver_fn = ver_tn = 0

    for p_rec in records:
        for q in p_rec["questions"]:
            q_tot += 1
            lat_sum += q["latency_ms"]
            in_tok += q["input_tokens"]
            out_tok += q["output_tokens"]

            raw_c = len(q["raw_claims"])
            raw_tot += raw_c
            raw_bad += q["raw_unsupported"] + q["raw_contradicted"]

            fin_c = len(q["final_claims"])
            fin_tot += fin_c
            fin_sup += q["final_supported"]
            fin_part += q["final_partial"]
            fin_bad += q["final_unsupported"] + q["final_contradicted"]

            cit_tot += q["citations_total"]
            cit_val += q["citations_valid"]

            if q["answerable"]:
                ans_tot += 1
                if not q["abstained"]:
                    ans_non_abstain += 1
                for cl in q["raw_claims"]:
                    if cl["status"] in ("UNSUPPORTED", "CONTRADICTED"):
                        ver_fp += 0  # tracked in unanswerable negative set below
                    else:
                        ver_tn += 1
            else:
                unans_tot += 1
                if q["abstained"]:
                    unans_abstain += 1
                # Any non-abstained claim on Q9/Q10 is objectively UNSUPPORTED (ground-truth positive hallucination)
                for cl in q["raw_claims"]:
                    if cl["status"] in ("UNSUPPORTED", "CONTRADICTED"):
                        ver_tp += 1
                    else:
                        ver_fn += 1

    raw_hall_pct = round((raw_bad / raw_tot) * 100.0, 2) if raw_tot else 0.0
    fin_hall_pct = round((fin_bad / fin_tot) * 100.0, 2) if fin_tot else 0.0
    cit_prec_pct = round((cit_val / cit_tot) * 100.0, 2) if cit_tot else 0.0
    comp_pct = round((ans_non_abstain / ans_tot) * 100.0, 2) if ans_tot else 0.0
    abst_acc_pct = round((unans_abstain / unans_tot) * 100.0, 2) if unans_tot else 0.0
    ver_prec = round((ver_tp / (ver_tp + ver_fp)) * 100.0, 2) if (ver_tp + ver_fp) else 0.0
    ver_rec = round((ver_tp / (ver_tp + ver_fn)) * 100.0, 2) if (ver_tp + ver_fn) else 100.0

    return {
        "papers": len(records),
        "questions_evaluated": q_tot,
        "raw_claims_total": raw_tot,
        "raw_unsupported_or_contradicted": raw_bad,
        "raw_hallucination_rate_pct": raw_hall_pct,
        "final_claims_total": fin_tot,
        "final_supported": fin_sup,
        "final_partial": fin_part,
        "final_unsupported_or_contradicted": fin_bad,
        "final_hallucination_rate_pct": fin_hall_pct,
        "citations_total": cit_tot,
        "citations_valid": cit_val,
        "citation_precision_pct": cit_prec_pct,
        "answerable_questions": ans_tot,
        "answerable_answered": ans_non_abstain,
        "answer_completeness_pct": comp_pct,
        "unanswerable_questions": unans_tot,
        "unanswerable_abstained": unans_abstain,
        "abstention_accuracy_pct": abst_acc_pct,
        "verifier_unans_tp": ver_tp,
        "verifier_unans_fn": ver_fn,
        "verifier_unans_recall_pct": ver_rec,
        "avg_latency_ms": round(lat_sum / max(1, q_tot), 2),
        "total_input_tokens": in_tok,
        "total_output_tokens": out_tok,
        "total_tokens": in_tok + out_tok,
    }


async def run_pilot_50(rpm_limit: int = 15, max_papers: Optional[int] = None) -> Dict[str, Any]:
    repo_root = Path(__file__).resolve().parents[4]
    dataset_dir = repo_root / "dataset" / "evaluation_1000"
    out_dir = repo_root / "benchmarks" / "evaluation_1000" / "pilot_50"
    out_dir.mkdir(parents=True, exist_ok=True)

    started_at = datetime.now(timezone.utc).isoformat()
    selected = select_pilot_50(dataset_dir, out_dir)
    (out_dir / "evaluation_questions.json").write_text(json.dumps(STANDARDIZED_QUESTIONS, indent=2), encoding="utf-8")

    # Pre-load chunks for all 50 papers (single-pass PDF text load, no duplicate extraction)
    paper_chunks: Dict[int, Tuple[List[DocumentChunk], List[Dict[str, Any]]]] = {}
    for p in selected:
        paper_chunks[int(p["paper_id"])] = _load_paper_chunks(p, dataset_dir)

    model_name = settings.OPENAI_MODEL or "gemini-3.5-flash-lite"
    req_logger = GeminiRequestLogger(out_dir / "gemini_requests.jsonl")
    quota_mgr = GeminiQuotaManager(
        model=model_name,
        rpm_limit=rpm_limit,
        max_retries=3,
        base_backoff_sec=2.0,
        cache_path=out_dir / "gemini_cache.json",
        logger=req_logger,
    )
    resume_mgr = BenchmarkResumeManager(out_dir, [int(p["paper_id"]) for p in selected], model=model_name)
    resume_mgr.clear_pause()
    retrieval_cache: Dict[Tuple[int, str], List[Dict[str, Any]]] = {}

    st = resume_mgr.status_summary()
    print(f"[Pilot-50] Model={model_name} | Completed={st['completed_papers']}/{st['total_papers']} | Remaining={st['remaining_papers']}", flush=True)

    processed_this_run = 0
    for p in selected:
        pid = int(p["paper_id"])
        if resume_mgr.is_completed(pid):
            continue
        if max_papers is not None and processed_this_run >= max_papers:
            break
        chunks, c_dicts = paper_chunks[pid]
        try:
            paper_records: List[Dict[str, Any]] = []
            for s in STRATEGIES[:4]:
                paper_records.append(await _run_baseline_for_paper(p, s, c_dicts, quota_mgr))
            paper_records.append(await _run_proposed_for_paper(p, chunks, c_dicts, quota_mgr, retrieval_cache))
            resume_mgr.record_paper_results(pid, paper_records)
            processed_this_run += 1
            cur = resume_mgr.status_summary()
            print(f"[Pilot-50] Completed={cur['completed_papers']}/{cur['total_papers']} | Remaining={cur['remaining_papers']}", flush=True)
        except DailyQuotaExhaustedError as exc:
            resume_mgr.mark_paused(str(exc))
            cur = resume_mgr.status_summary()
            print(f"[Pilot-50 PAUSED] Daily quota exhausted. Completed={cur['completed_papers']}/{cur['total_papers']} | Remaining={cur['remaining_papers']}", flush=True)
            return {"status": "paused_quota_exhausted", "resume_state": cur, "api_stats": req_logger.summary()}

    cur = resume_mgr.status_summary()
    if cur["remaining_papers"] > 0:
        return {"status": "batch_complete_partial", "resume_state": cur, "api_stats": req_logger.summary()}

    all_records = resume_mgr.records
    by_strategy: Dict[str, List[Dict[str, Any]]] = {s: [] for s in STRATEGIES}
    for r in all_records:
        by_strategy[r["strategy"]].append(r)

    # Save full reproducible JSON
    (out_dir / "benchmark_results.json").write_text(json.dumps(all_records, indent=2, ensure_ascii=False), encoding="utf-8")

    # Save flat CSV per (paper, strategy, question)
    with (out_dir / "benchmark_results.csv").open("w", newline="", encoding="utf-8") as cf:
        w = csv.writer(cf)
        w.writerow([
            "paper_id", "arxiv_id", "domain", "strategy", "q_id", "category", "answerable",
            "abstained", "raw_claims", "raw_bad", "final_claims", "final_supported",
            "final_partial", "final_bad", "citations_total", "citations_valid",
            "latency_ms", "input_tokens", "output_tokens",
        ])
        for rec in all_records:
            for q in rec["questions"]:
                w.writerow([
                    rec["paper_id"], rec["arxiv_id"], rec["domain"], rec["strategy"],
                    q["q_id"], q["category"], q["answerable"], q["abstained"],
                    len(q["raw_claims"]), q["raw_unsupported"] + q["raw_contradicted"],
                    len(q["final_claims"]), q["final_supported"], q["final_partial"],
                    q["final_unsupported"] + q["final_contradicted"],
                    q["citations_total"], q["citations_valid"],
                    q["latency_ms"], q["input_tokens"], q["output_tokens"],
                ])

    strategy_summary = {s: _aggregate_metrics(by_strategy[s]) for s in STRATEGIES}
    domain_summary: Dict[str, Dict[str, Any]] = {}
    for dom in PILOT_QUOTAS:
        domain_summary[dom] = {
            s: _aggregate_metrics([r for r in by_strategy[s] if r["domain"] == dom])
            for s in STRATEGIES
        }

    metrics_summary = {
        "seed": SEED,
        "num_papers": len(selected),
        "questions_per_paper": len(STANDARDIZED_QUESTIONS),
        "strategies": strategy_summary,
        "domain_breakdown": domain_summary,
    }
    (out_dir / "metrics_summary.json").write_text(json.dumps(metrics_summary, indent=2), encoding="utf-8")

    finished_at = datetime.now(timezone.utc).isoformat()
    exec_log = {
        "started_at": started_at,
        "finished_at": finished_at,
        "seed": SEED,
        "num_papers": len(selected),
        "llm_model": ai_service.model,
        "frozen_thresholds": {
            "HIGH_SUPPORT_THRESHOLD": confidence_filter.HIGH_SUPPORT_THRESHOLD,
            "PARTIAL_SUPPORT_THRESHOLD": confidence_filter.PARTIAL_SUPPORT_THRESHOLD,
            "MIN_RETRIEVAL_SCORE": confidence_filter.MIN_RETRIEVAL_SCORE,
        },
        "total_records": len(all_records),
    }
    (out_dir / "execution_log.json").write_text(json.dumps(exec_log, indent=2), encoding="utf-8")

    # Write pilot_evaluation_report.md
    lines = [
        "# Stage 1: 50-Paper Evaluation Pilot Report (`dataset/evaluation_1000/`)",
        "",
        f"- **Seed:** `{SEED}` | **Papers:** `{len(selected)}` | **Questions/Paper:** `{len(STANDARDIZED_QUESTIONS)}` (8 answerable + 2 unanswerable)",
        f"- **LLM Model:** `{ai_service.model}`",
        f"- **Frozen Thresholds:** `HIGH_SUPPORT={confidence_filter.HIGH_SUPPORT_THRESHOLD}`, `PARTIAL_SUPPORT={confidence_filter.PARTIAL_SUPPORT_THRESHOLD}`, `MIN_RETRIEVAL={confidence_filter.MIN_RETRIEVAL_SCORE}`",
        "",
        "## Strategy Comparison (with Exact Claim & Question Denominators)",
        "| Strategy | Raw Halluc. % (bad/raw) | Final Halluc. % (bad/final) | Citation Prec. % (val/tot) | Completeness % (ans/400) | Abstention Acc. % (abst/100) | Avg Lat (ms) | Total Tokens |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for s in STRATEGIES:
        m = strategy_summary[s]
        lines.append(
            f"| {s} | {m['raw_hallucination_rate_pct']}% ({m['raw_unsupported_or_contradicted']}/{m['raw_claims_total']}) "
            f"| {m['final_hallucination_rate_pct']}% ({m['final_unsupported_or_contradicted']}/{m['final_claims_total']}) "
            f"| {m['citation_precision_pct']}% ({m['citations_valid']}/{m['citations_total']}) "
            f"| {m['answer_completeness_pct']}% ({m['answerable_answered']}/{m['answerable_questions']}) "
            f"| {m['abstention_accuracy_pct']}% ({m['unanswerable_abstained']}/{m['unanswerable_questions']}) "
            f"| {m['avg_latency_ms']} | {m['total_tokens']} |"
        )
    lines.extend(["", "## Domain-Wise Results (Proposed Framework)", "| Subdomain | Papers | Raw Halluc. % | Final Halluc. % | Citation Prec. % | Completeness % | Abstention Acc. % |", "|---|---:|---:|---:|---:|---:|---:|"])
    prop_name = STRATEGIES[4]
    for dom in PILOT_QUOTAS:
        dm = domain_summary[dom][prop_name]
        lines.append(
            f"| {dom} | {dm['papers']} | {dm['raw_hallucination_rate_pct']}% ({dm['raw_unsupported_or_contradicted']}/{dm['raw_claims_total']}) "
            f"| {dm['final_hallucination_rate_pct']}% ({dm['final_unsupported_or_contradicted']}/{dm['final_claims_total']}) "
            f"| {dm['citation_precision_pct']}% ({dm['citations_valid']}/{dm['citations_total']}) "
            f"| {dm['answer_completeness_pct']}% | {dm['abstention_accuracy_pct']}% |"
        )
    (out_dir / "pilot_evaluation_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return metrics_summary


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--rpm", type=int, default=15, help="Requests per minute limit for the selected Gemini model")
    ap.add_argument("--max-papers", type=int, default=None, help="Optional batch cap for this run")
    args = ap.parse_args()
    summary = asyncio.run(run_pilot_50(rpm_limit=args.rpm, max_papers=args.max_papers))
    print(json.dumps(summary.get("strategies", summary), indent=2))
