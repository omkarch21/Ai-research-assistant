import argparse
import csv
import json
import random
import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import httpx

from pypdf import PdfReader
from app.services.pdf_engine.pdfplumber_parser import PdfPlumberParser

ARXIV_API_URL = "https://export.arxiv.org/api/query"
ATOM_NS = {"atom": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}
SEED = 42

# Target totals for all 1,000 papers across the 7 CS subdomains
SUBDOMAIN_TARGETS: Dict[str, int] = {
    "Artificial Intelligence": 150,
    "Machine Learning": 150,
    "Data Science": 140,
    "Software Engineering": 140,
    "Cyber Security": 140,
    "Cloud Computing": 140,
    "General Computer Science": 140,
}

# Candidate arXiv API queries per subdomain (cs.DS excluded from Data Science; cs.CL/CV/NI excluded from General CS auto-mapping)
SUBDOMAIN_QUERIES: List[Tuple[str, str]] = [
    ("Artificial Intelligence", "cat:cs.AI"),
    ("Machine Learning", "cat:cs.LG"),
    ("Data Science", "(cat:cs.DB OR cat:cs.IR)"),
    ("Software Engineering", "cat:cs.SE"),
    ("Cyber Security", "cat:cs.CR"),
    ("Cloud Computing", "cat:cs.DC"),
    ("General Computer Science", "(cat:cs.DS OR cat:cs.CC OR cat:cs.AR OR cat:cs.OS OR cat:cs.PL)"),
]

SUBDOMAIN_KEYWORDS: Dict[str, List[str]] = {
    "Artificial Intelligence": [
        "agent", "multi-agent", "reasoning", "planning", "knowledge graph", "autonomous",
        "llm", "large language model", "decision-making", "logic", "symbolic", "inference",
    ],
    "Machine Learning": [
        "neural network", "deep learning", "reinforcement learning", "gradient", "training",
        "transformer", "representation learning", "classification", "diffusion", "optimization",
    ],
    "Data Science": [
        "database", "sql", "query", "data mining", "analytics", "information retrieval",
        "recommender", "search engine", "indexing", "tabular", "big data", "rag", "data agent",
    ],
    "Software Engineering": [
        "software", "code", "program repair", "bug", "testing", "debugging", "refactoring",
        "static analysis", "compiler", "repository", "developer", "coding agent",
    ],
    "Cyber Security": [
        "security", "cryptography", "privacy", "attack", "vulnerability", "malware",
        "encryption", "authentication", "intrusion", "poisoning", "adversarial", "zero-trust",
    ],
    "Cloud Computing": [
        "cloud", "distributed", "kubernetes", "serverless", "microservice", "scheduling",
        "datacenter", "serving", "cluster", "fault tolerance", "consensus", "edge-cloud",
    ],
    "General Computer Science": [
        "algorithm", "complexity", "data structure", "operating system", "architecture",
        "hardware", "processor", "memory", "programming language", "type system", "graph algorithm",
    ],
}


def classify_cs_subdomain(title: str, abstract: str, categories: List[str]) -> str:
    """
    Classifies a paper using its primary contribution (title + abstract) alongside arXiv categories.
    Never maps cs.DS to Data Science or auto-maps cs.CL/cs.CV/cs.NI to General CS.
    """
    text = f"{title} {abstract}".lower()
    scores: Dict[str, float] = {sd: 0.0 for sd in SUBDOMAIN_TARGETS}

    for sd, kws in SUBDOMAIN_KEYWORDS.items():
        for kw in kws:
            if kw in text:
                scores[sd] += 2.0 if kw in title.lower() else 1.0

    # Category prior (strictly CS categories, without cs.DS->Data Science or cs.CL/CV/NI->General CS)
    cat_set = set(categories)
    if "cs.AI" in cat_set:
        scores["Artificial Intelligence"] += 2.5
    if "cs.LG" in cat_set:
        scores["Machine Learning"] += 2.5
    if "cs.DB" in cat_set or "cs.IR" in cat_set:
        scores["Data Science"] += 2.5
    if "cs.SE" in cat_set:
        scores["Software Engineering"] += 2.5
    if "cs.CR" in cat_set:
        scores["Cyber Security"] += 2.5
    if "cs.DC" in cat_set:
        scores["Cloud Computing"] += 2.5
    if cat_set.intersection({"cs.DS", "cs.CC", "cs.AR", "cs.OS", "cs.PL"}):
        scores["General Computer Science"] += 2.5

    return max(scores.items(), key=lambda kv: kv[1])[0]


def _extract_pdf_text_safe(pdf_path: Path, timeout_sec: int = 15) -> Tuple[int, str]:
    """Extracts page-by-page text in an isolated subprocess with a hard timeout to prevent malformed-PDF hangs."""
    code = "\n".join([
        "import json, sys",
        "from pathlib import Path",
        "from pypdf import PdfReader",
        "from app.services.pdf_engine.pdfplumber_parser import PdfPlumberParser",
        "p = Path(sys.argv[1])",
        "pages = []",
        "txt = ''",
        "try:",
        "    r = PdfReader(str(p))",
        "    pages = [(i + 1, (pg.extract_text() or '').strip()) for i, pg in enumerate(r.pages)]",
        "    txt = '\\n\\n'.join(f'[Page {pg}]\\n{t}' for pg, t in pages if t)",
        "except Exception:",
        "    txt = ''",
        "if len(txt) < 1000:",
        "    pages = [(pg, t.strip()) for pg, t in PdfPlumberParser().extract_pages_text(str(p)) if t and t.strip()]",
        "    txt = '\\n\\n'.join(f'[Page {pg}]\\n{t}' for pg, t in pages)",
        "txt = txt.encode('utf-8', errors='ignore').decode('utf-8')",
        "print(json.dumps({'pages': len(pages), 'text': txt}))",
    ])
    proc = subprocess.run(
        [sys.executable, "-c", code, str(pdf_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="ignore",
        timeout=timeout_sec,
    )
    if proc.returncode != 0 or not proc.stdout.strip():
        return 0, ""
    data = json.loads(proc.stdout.strip().splitlines()[-1])
    return int(data.get("pages", 0)), str(data.get("text", ""))


def _normalize_title(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (title or "").lower()).strip()


def _parse_arxiv_feed(xml_text: str) -> Tuple[List[Dict[str, Any]], int]:
    root = ET.fromstring(xml_text)
    records: List[Dict[str, Any]] = []
    missing_meta = 0
    for entry in root.findall("atom:entry", ATOM_NS):
        raw_id = (entry.findtext("atom:id", "", ATOM_NS) or "").strip()
        if "/abs/" not in raw_id:
            missing_meta += 1
            continue
        id_with_ver = raw_id.split("/abs/")[-1]
        m_ver = re.match(r"^(.+?)(v\d+)$", id_with_ver)
        base_id = m_ver.group(1) if m_ver else id_with_ver
        version = m_ver.group(2) if m_ver else "v1"

        title = re.sub(r"\s+", " ", (entry.findtext("atom:title", "", ATOM_NS) or "")).strip()
        abstract = re.sub(r"\s+", " ", (entry.findtext("atom:summary", "", ATOM_NS) or "")).strip()
        published = (entry.findtext("atom:published", "", ATOM_NS) or "").strip()
        year = int(published[:4]) if len(published) >= 4 and published[:4].isdigit() else None
        authors = ", ".join(
            (a.findtext("atom:name", "", ATOM_NS) or "").strip()
            for a in entry.findall("atom:author", ATOM_NS)
            if (a.findtext("atom:name", "", ATOM_NS) or "").strip()
        )
        categories = [
            c.attrib.get("term", "").strip()
            for c in entry.findall("atom:category", ATOM_NS)
            if c.attrib.get("term")
        ]
        if not title or not authors or len(abstract) < 50 or not any(cat.startswith("cs.") for cat in categories):
            missing_meta += 1
            continue

        pdf_url = f"https://arxiv.org/pdf/{id_with_ver}.pdf"
        for lnk in entry.findall("atom:link", ATOM_NS):
            if lnk.attrib.get("title") == "pdf" and lnk.attrib.get("href"):
                href = lnk.attrib["href"]
                pdf_url = href if href.endswith(".pdf") else f"{href}.pdf"
                break

        doi_el = entry.find("arxiv:doi", ATOM_NS)
        doi = (doi_el.text or "").strip() if doi_el is not None and doi_el.text else ""

        records.append({
            "arxiv_id": base_id,
            "version": version,
            "id_with_version": id_with_ver,
            "title": title,
            "authors": authors,
            "year": year,
            "published_date": published,
            "categories": categories,
            "abstract": abstract,
            "doi": doi,
            "source_url": f"https://arxiv.org/abs/{id_with_ver}",
            "pdf_url": pdf_url,
        })
    return records, missing_meta


def _save_outputs(
    out_dir: Path,
    selected: List[Dict[str, Any]],
    stats: Dict[str, Any],
) -> None:
    manifest_path = out_dir / "manifest.csv"
    with manifest_path.open("w", newline="", encoding="utf-8") as mf:
        w = csv.writer(mf)
        w.writerow([
            "paper_id", "arxiv_id", "version", "domain", "categories", "year",
            "title", "pdf_url", "pdf_path", "extracted_text_path", "page_count",
            "extracted_chars", "pdf_bytes",
        ])
        for p in selected:
            w.writerow([
                p["paper_id"], p["arxiv_id"], p["version"], p["domain"],
                ";".join(p["categories"]), p["year"], p["title"], p["pdf_url"],
                p["pdf_path"], p["extracted_text_path"], p["page_count"],
                p["extracted_chars"], p["pdf_bytes"],
            ])

    (out_dir / "metadata.json").write_text(json.dumps(selected, indent=2, ensure_ascii=False), encoding="utf-8")


def build_arxiv_dataset(full: bool = True, api_delay: float = 3.0, pdf_delay: float = 0.4) -> Dict[str, Any]:
    rng = random.Random(SEED)
    repo_root = Path(__file__).resolve().parents[4]
    out_dir = repo_root / "dataset" / "evaluation_1000"
    papers_dir = out_dir / "papers"
    text_dir = out_dir / "extracted_text"
    out_dir.mkdir(parents=True, exist_ok=True)
    papers_dir.mkdir(parents=True, exist_ok=True)
    text_dir.mkdir(parents=True, exist_ok=True)

    # Preserve existing validated pilot records and count toward domain targets
    selected: List[Dict[str, Any]] = []
    meta_path = out_dir / "metadata.json"
    if meta_path.exists():
        try:
            existing = json.loads(meta_path.read_text(encoding="utf-8"))
            if isinstance(existing, list):
                for item in existing:
                    p_file = out_dir / item.get("pdf_path", "")
                    t_file = out_dir / item.get("extracted_text_path", "")
                    if p_file.exists() and t_file.exists() and p_file.stat().st_size > 1024:
                        selected.append(item)
        except Exception:
            selected = []

    seen_ids = {p["arxiv_id"] for p in selected}
    seen_titles = {_normalize_title(p["title"]) for p in selected}
    domain_counts: Dict[str, int] = {sd: 0 for sd in SUBDOMAIN_TARGETS}
    for p in selected:
        if p["domain"] in domain_counts:
            domain_counts[p["domain"]] += 1

    parser = PdfPlumberParser()
    headers = {"User-Agent": "AI-Research-Assistant-Eval/1.0 (academic research benchmark)"}

    failed_downloads = 0
    extraction_failures = 0
    missing_metadata_count = 0
    duplicate_records = 0
    failure_log: List[Dict[str, Any]] = []

    with httpx.Client(timeout=httpx.Timeout(25.0, connect=10.0, read=15.0), follow_redirects=True, headers=headers) as client:
        for idx_sub, (target_subdomain, query) in enumerate(SUBDOMAIN_QUERIES):
            needed_total = SUBDOMAIN_TARGETS[target_subdomain] if full else min(2, SUBDOMAIN_TARGETS[target_subdomain])
            start = 0
            batch_size = 50
            api_retries = 0
            print(f"[Subdomain] {target_subdomain}: {domain_counts[target_subdomain]}/{needed_total}", flush=True)

            while domain_counts[target_subdomain] < needed_total and start < 2500:
                time.sleep(api_delay)
                try:
                    print(f"[API GET] {target_subdomain} start={start}", flush=True)
                    resp = client.get(
                        ARXIV_API_URL,
                        params={
                            "search_query": query,
                            "start": start,
                            "max_results": batch_size,
                            "sortBy": "submittedDate",
                            "sortOrder": "descending",
                        },
                    )
                    if resp.status_code in (429, 503):
                        api_retries += 1
                        print(f"[API {resp.status_code}] {target_subdomain} retry={api_retries}", flush=True)
                        if api_retries >= 5:
                            break
                        time.sleep(10.0)
                        continue
                    resp.raise_for_status()
                    api_retries = 0
                    print(f"[API OK] {target_subdomain} start={start} bytes={len(resp.text)}", flush=True)
                except Exception as e:
                    print(f"[API ERR] {target_subdomain} start={start}: {e}", flush=True)
                    failure_log.append({"stage": "api", "subdomain": target_subdomain, "start": start, "error": str(e)})
                    time.sleep(5.0)
                    start += batch_size
                    continue

                candidates, miss_cnt = _parse_arxiv_feed(resp.text)
                missing_metadata_count += miss_cnt
                if not candidates:
                    break

                # Deterministic seeded shuffle within page batch for sampling diversity
                rng.shuffle(candidates)

                for rec in candidates:
                    if domain_counts[target_subdomain] >= needed_total:
                        break
                    norm_t = _normalize_title(rec["title"])
                    if rec["arxiv_id"] in seen_ids or norm_t in seen_titles:
                        duplicate_records += 1
                        continue

                    assigned_domain = classify_cs_subdomain(rec["title"], rec["abstract"], rec["categories"])
                    domain_target = SUBDOMAIN_TARGETS[assigned_domain] if full else min(2, SUBDOMAIN_TARGETS[assigned_domain])
                    if domain_counts[assigned_domain] >= domain_target:
                        continue

                    safe_id = rec["arxiv_id"].replace("/", "_")
                    pdf_path = papers_dir / f"{safe_id}.pdf"
                    txt_path = text_dir / f"{safe_id}.txt"

                    pdf_ok = False
                    pdf_bytes = 0
                    if pdf_path.exists() and pdf_path.stat().st_size > 1024:
                        with pdf_path.open("rb") as pf:
                            if pf.read(4) == b"%PDF":
                                pdf_ok = True
                                pdf_bytes = pdf_path.stat().st_size

                    if not pdf_ok:
                        time.sleep(min(pdf_delay, 0.35))
                        try:
                            with client.stream("GET", rec["pdf_url"], timeout=httpx.Timeout(25.0, connect=10.0, read=15.0)) as pr:
                                c_len = int(pr.headers.get("content-length") or 0)
                                if pr.status_code != 200 or c_len > 25_000_000:
                                    failed_downloads += 1
                                    print(f"[DL SKIP] {rec['arxiv_id']} status={pr.status_code} len={c_len}", flush=True)
                                    failure_log.append({"stage": "pdf_download", "arxiv_id": rec["arxiv_id"], "status": pr.status_code, "content_length": c_len})
                                else:
                                    chunks = []
                                    total_dl = 0
                                    for chunk in pr.iter_bytes(chunk_size=65536):
                                        total_dl += len(chunk)
                                        if total_dl > 25_000_000:
                                            break
                                        chunks.append(chunk)
                                    raw_pdf = b"".join(chunks)
                                    if raw_pdf[:4] == b"%PDF" and 1024 < len(raw_pdf) <= 25_000_000:
                                        pdf_path.write_bytes(raw_pdf)
                                        pdf_ok = True
                                        pdf_bytes = len(raw_pdf)
                                    else:
                                        failed_downloads += 1
                                        print(f"[DL INVALID] {rec['arxiv_id']} bytes={len(raw_pdf)}", flush=True)
                                        failure_log.append({"stage": "pdf_download", "arxiv_id": rec["arxiv_id"], "status": pr.status_code, "bytes": len(raw_pdf)})
                        except Exception as e:
                            failed_downloads += 1
                            print(f"[DL ERR] {rec['arxiv_id']}: {e}", flush=True)
                            failure_log.append({"stage": "pdf_download", "arxiv_id": rec["arxiv_id"], "error": str(e)})

                    if not pdf_ok:
                        continue

                    try:
                        if txt_path.exists() and txt_path.stat().st_size > 1000:
                            full_text = txt_path.read_text(encoding="utf-8", errors="ignore")
                            num_pages = max(2, full_text.count("[Page "))
                        else:
                            num_pages, full_text = _extract_pdf_text_safe(pdf_path, timeout_sec=15)
                    except Exception as e:
                        num_pages, full_text = 0, ""
                        failure_log.append({"stage": "extract", "arxiv_id": rec["arxiv_id"], "error": str(e)})

                    if len(full_text) < 1000 or num_pages < 2:
                        extraction_failures += 1
                        print(f"[EXT FAIL] {rec['arxiv_id']} pages={num_pages} chars={len(full_text)}", flush=True)
                        failure_log.append({"stage": "extract_validation", "arxiv_id": rec["arxiv_id"], "pages": num_pages, "chars": len(full_text)})
                        pdf_path.unlink(missing_ok=True)
                        continue

                    full_text = full_text.encode("utf-8", errors="ignore").decode("utf-8")
                    txt_path.write_text(full_text, encoding="utf-8", errors="ignore")
                    seen_ids.add(rec["arxiv_id"])
                    seen_titles.add(norm_t)
                    domain_counts[assigned_domain] += 1

                    selected.append({
                        "paper_id": len(selected) + 1,
                        "arxiv_id": rec["arxiv_id"],
                        "version": rec["version"],
                        "title": rec["title"],
                        "authors": rec["authors"],
                        "year": rec["year"],
                        "published_date": rec["published_date"],
                        "domain": assigned_domain,
                        "categories": rec["categories"],
                        "doi": rec["doi"] or None,
                        "source_url": rec["source_url"],
                        "pdf_url": rec["pdf_url"],
                        "pdf_path": f"papers/{safe_id}.pdf",
                        "extracted_text_path": f"extracted_text/{safe_id}.txt",
                        "page_count": num_pages,
                        "extracted_chars": len(full_text),
                        "pdf_bytes": pdf_bytes,
                        "abstract": rec["abstract"],
                        "summary": "",
                        "problem_statement": "",
                        "objectives": "",
                        "methodology": "",
                        "dataset_used": "",
                        "evaluation_metrics": "",
                        "results": "",
                        "contributions": [],
                        "limitations": [],
                        "future_work": "",
                    })

                    if len(selected) % 10 == 0:
                        _save_outputs(out_dir, selected, {})
                        (out_dir / "failures_log.json").write_text(json.dumps(failure_log, indent=2), encoding="utf-8")
                        print(f"[Progress] {len(selected)}/1000 | {domain_counts}", flush=True)

                start += batch_size

    for idx_p, item in enumerate(selected, start=1):
        item["paper_id"] = idx_p
    _save_outputs(out_dir, selected, {})

    total_pdf_bytes = sum(p["pdf_bytes"] for p in selected)
    total_text_bytes = sum((out_dir / p["extracted_text_path"]).stat().st_size for p in selected if (out_dir / p["extracted_text_path"]).exists())
    attempted_pdfs = len(selected) + failed_downloads + extraction_failures
    pdf_val_rate = round(((len(selected) + extraction_failures) / max(1, attempted_pdfs)) * 100.0, 2)
    ext_rate = round((len(selected) / max(1, len(selected) + extraction_failures)) * 100.0, 2)

    report_md = (
        "# arXiv 1,000-Paper Evaluation Dataset Quality Report\n\n"
        f"- **Seed:** `{SEED}`\n"
        f"- **Valid Unique Papers:** {len(selected)}\n"
        f"- **PDF Validation Rate:** {pdf_val_rate}% (failed downloads: {failed_downloads})\n"
        f"- **Text Extraction Success Rate (`PdfPlumberParser`):** {ext_rate}% (extraction failures: {extraction_failures})\n"
        f"- **Skipped Missing Metadata Entries:** {missing_metadata_count}\n"
        f"- **Skipped Duplicate Records:** {duplicate_records}\n"
        f"- **Total PDF Storage:** {round(total_pdf_bytes / (1024 * 1024), 2)} MB ({round(total_pdf_bytes / (1024 * 1024 * 1024), 3)} GB)\n"
        f"- **Total Extracted Text Storage:** {round(total_text_bytes / (1024 * 1024), 2)} MB\n\n"
        "## Domain Distribution\n"
        "| Subdomain | Count | Target |\n|---|---:|---:|\n"
        + "\n".join(f"| {sd} | {domain_counts[sd]} | {SUBDOMAIN_TARGETS[sd]} |" for sd in SUBDOMAIN_TARGETS)
        + "\n"
    )
    (out_dir / "data_quality_report.md").write_text(report_md, encoding="utf-8")
    (out_dir / "failures_log.json").write_text(json.dumps(failure_log, indent=2), encoding="utf-8")

    return {
        "valid_unique_papers": len(selected),
        "domain_counts": domain_counts,
        "pdf_validation_rate": pdf_val_rate,
        "extraction_success_rate": ext_rate,
        "failed_downloads": failed_downloads,
        "extraction_failures": extraction_failures,
        "missing_metadata": missing_metadata_count,
        "duplicate_records": duplicate_records,
        "total_pdf_mb": round(total_pdf_bytes / (1024 * 1024), 2),
        "total_text_mb": round(total_text_bytes / (1024 * 1024), 2),
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--full", action="store_true", help="Run full 1000-paper build")
    args = ap.parse_args()
    res = build_arxiv_dataset(full=args.full)
    print(json.dumps(res, indent=2))
