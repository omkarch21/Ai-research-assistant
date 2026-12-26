"""
Deterministic Evidence Reconstruction & Citation Provenance Validator (Phase 30).

Resolves model-selected paragraph identifiers strictly against the supplied
candidate paragraph set, verifies document ID, ownership, and document version,
deduplicates preserving order, and explicitly separates source provenance from
independent factual verification.
"""

from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional, Tuple


_PID_PATTERN = re.compile(r"^P\d+$")


def extract_first_json_dict(raw_text: str) -> Tuple[Optional[Dict[str, Any]], str]:
    """Parse strict JSON object or extract the first JSON object from model output."""
    txt = (raw_text or "").strip()
    if not txt:
        return None, "empty"

    if txt.startswith("```"):
        lines = txt.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        txt = "\n".join(lines).strip()

    try:
        obj = json.loads(txt)
        if isinstance(obj, dict):
            return obj, "valid_json"
        if obj is None or obj == "null":
            return None, "null_json"
        return None, "non_dict_json"
    except json.JSONDecodeError:
        pass

    depth = 0
    start = -1
    in_string = False
    escape = False
    for i, ch in enumerate(txt):
        if escape:
            escape = False
            continue
        if ch == "\\" and in_string:
            escape = True
            continue
        if ch == '"':
            in_string = not in_string
            continue
        if in_string:
            continue
        if ch == "{":
            if depth == 0:
                start = i
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0 and start != -1:
                try:
                    obj = json.loads(txt[start : i + 1])
                    if isinstance(obj, dict):
                        return obj, "extract_success"
                except json.JSONDecodeError:
                    start = -1
    return None, "extract_failure"


class EvidenceReconstructor:
    """Validates selected paragraph IDs and reconstructs verbatim paper evidence."""

    PROVENANCE_NOTICE = (
        "Valid paragraph IDs confirm source provenance within this document; "
        "they do not independently prove factual correctness."
    )

    @classmethod
    def reconstruct(
        cls,
        *,
        raw_response: str,
        alias_to_pid: Dict[str, str],
        candidate_paragraphs: List[Dict[str, Any]],
        all_paragraphs_by_id: Dict[str, Dict[str, Any]],
        expected_document_id: int,
        expected_user_id: int,
        paper_owner_id: int,
        expected_document_version: str,
    ) -> Dict[str, Any]:
        """Reconstruct verified provenance evidence from a structured JSON model response."""
        if int(paper_owner_id) != int(expected_user_id):
            raise PermissionError("Unauthorized cross-user document access rejected during evidence reconstruction.")

        obj, parse_status = extract_first_json_dict(raw_response)
        if obj is None:
            return {
                "parse_status": parse_status,
                "answer": "",
                "empty_answer": True,
                "raw_selected_ids": [],
                "evidence_items": [],
                "citations": [],
                "invalid_citations": [],
                "provenance_status": "malformed_json",
                "evidence_availability": "unavailable",
                "warnings": [
                    f"Model output could not be parsed as a valid JSON object ({parse_status})."
                ],
            }

        raw_answer = obj.get("answer")
        if raw_answer is None:
            answer_str = ""
        elif isinstance(raw_answer, str):
            answer_str = raw_answer.strip()
        elif isinstance(raw_answer, list):
            answer_str = " ".join(str(x) for x in raw_answer).strip()
        else:
            answer_str = str(raw_answer).strip()

        raw_ids = obj.get("selected_paragraph_ids", obj.get("evidence", []))
        if raw_ids is None:
            raw_ids_list: List[Any] = []
        elif isinstance(raw_ids, list):
            raw_ids_list = raw_ids
        else:
            raw_ids_list = [raw_ids]

        candidate_pid_set = {str(c.get("paragraph_id")) for c in candidate_paragraphs if c.get("paragraph_id")}
        seen_pids = set()
        evidence_items: List[Dict[str, Any]] = []
        citations: List[Dict[str, Any]] = []
        invalid_citations: List[Dict[str, str]] = []

        for entry in raw_ids_list:
            raw_key = str(entry).strip()
            if not raw_key:
                invalid_citations.append({"raw_id": str(entry), "reason": "empty_identifier"})
                continue

            # Explicit cross-document pattern guard (e.g. "paper9:P0", "doc2:P1")
            if ":" in raw_key or not (_PID_PATTERN.match(raw_key)):
                invalid_citations.append({"raw_id": raw_key, "reason": "invalid_or_cross_document_identifier"})
                continue

            resolved_pid: Optional[str] = None
            if raw_key in alias_to_pid:
                resolved_pid = alias_to_pid[raw_key]
            elif raw_key in candidate_pid_set:
                resolved_pid = raw_key

            if not resolved_pid:
                reason = (
                    "outside_candidate_set"
                    if raw_key in all_paragraphs_by_id
                    else "unknown_paragraph_identifier"
                )
                invalid_citations.append({"raw_id": raw_key, "reason": reason})
                continue

            if resolved_pid not in candidate_pid_set:
                invalid_citations.append({"raw_id": raw_key, "reason": "outside_candidate_set"})
                continue

            record = all_paragraphs_by_id.get(resolved_pid)
            if not record:
                invalid_citations.append({"raw_id": raw_key, "reason": "missing_source_paragraph"})
                continue

            rec_doc_id = record.get("document_id")
            if rec_doc_id is not None and int(rec_doc_id) != int(expected_document_id):
                invalid_citations.append({"raw_id": raw_key, "reason": "cross_document_mismatch"})
                continue

            rec_ver = record.get("document_version")
            if expected_document_version and rec_ver and rec_ver != expected_document_version:
                invalid_citations.append({"raw_id": raw_key, "reason": "document_version_mismatch"})
                continue

            if resolved_pid in seen_pids:
                continue
            seen_pids.add(resolved_pid)

            orig_text = str(record.get("original_text") or "")
            section_title = record.get("section_title")
            page_number = record.get("page_number")
            page_range = record.get("page_range")
            doc_order = int(record.get("document_order", 0))
            bboxes = list(record.get("bboxes") or [])

            evidence_items.append(
                {
                    "rank": len(evidence_items) + 1,
                    "paragraph_id": resolved_pid,
                    "prompt_alias": raw_key,
                    "document_id": expected_document_id,
                    "document_version": rec_ver or expected_document_version,
                    "document_order": doc_order,
                    "original_text": orig_text,
                    "section_title": section_title,
                    "page_number": page_number,
                    "page_range": page_range,
                    "bboxes": bboxes,
                    "has_exact_coordinates": len(bboxes) > 0,
                }
            )
            citations.append(
                {
                    "section": section_title or f"Paragraph {resolved_pid}",
                    "page": page_number,
                    "excerpt": orig_text[:320] + ("..." if len(orig_text) > 320 else ""),
                    "paragraph_id": resolved_pid,
                    "relevance_score": next(
                        (c.get("score") for c in candidate_paragraphs if c.get("paragraph_id") == resolved_pid),
                        None,
                    ),
                }
            )

        warnings: List[str] = []
        if not answer_str:
            warnings.append("Model returned an empty answer string.")
        if invalid_citations:
            bad_labels = ", ".join(f"{ic['raw_id']} ({ic['reason']})" for ic in invalid_citations)
            warnings.append(f"Ignored invalid or ungrounded paragraph citations: {bad_labels}.")
        if not evidence_items:
            warnings.append("No valid supporting paragraph references were selected by the model.")
            avail = "none_selected" if not invalid_citations else "unresolved_only"
            prov = "no_valid_citations" if not invalid_citations else "invalid_citations_only"
        elif invalid_citations:
            avail = "partial_valid_references"
            prov = "partial_provenance"
        else:
            avail = "valid_references_available"
            prov = "valid_source_references"

        return {
            "parse_status": parse_status,
            "answer": answer_str,
            "empty_answer": answer_str == "",
            "raw_selected_ids": [str(x) for x in raw_ids_list],
            "evidence_items": evidence_items,
            "citations": citations,
            "invalid_citations": invalid_citations,
            "provenance_status": prov,
            "evidence_availability": avail,
            "warnings": warnings,
        }
