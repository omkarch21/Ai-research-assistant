import json
import re
from typing import Any, Dict, List, Optional, Tuple
from app.core.config import settings
from app.core.logging_config import logger
from app.models.paper import Paper
from app.services.ai_engine.ai_service import ai_service
from app.schemas.chat import CitationSource, VerifiedAnswerPayload
from app.services.chat_engine.context_retriever import context_retriever
from app.services.chat_engine.task_classifier import task_classifier
from app.services.prompt_framework.anti_hallucination import AntiHallucinationPromptBuilder
from app.services.verification import claim_verifier, citation_verifier, confidence_filter


class ChatService:
    """Conversational AI Assistant engine with paper context retention and source citations."""

    def _build_paper_context(self, paper: Paper) -> str:
        context_parts = [
            f"Paper Title: {paper.title}",
            f"Authors: {paper.authors or 'Unknown'}",
            f"Journal/Year: {paper.journal or ''} ({paper.publication_year or 'N/A'})",
            f"DOI: {paper.doi or 'N/A'}",
            f"Abstract: {paper.abstract or ''}",
        ]

        if paper.structured_content:
            try:
                sc = json.loads(paper.structured_content)
                sec_dict = sc.get("sections", {})
                for sec_name, text in sec_dict.items():
                    if text and len(text.strip()) > 10:
                        context_parts.append(f"--- Section: {sec_name.upper()} ---\n{text[:1500]}")
            except Exception:
                pass

        return "\n\n".join(context_parts)

    def _detect_source_citations(self, paper: Paper, query: str, response_text: str) -> List[Dict[str, Any]]:
        """
        Identifies relevant paper sections and generates authentic citation source references.
        Grounds citations in actual parsed paper sections rather than fabricating page numbers or canned quotes.
        """
        citations = []
        q_lower = query.lower()

        # Parse stored structured content if available
        sc_sections = {}
        if paper.structured_content:
            try:
                sc_data = json.loads(paper.structured_content)
                sc_sections = sc_data.get("sections", {})
            except Exception:
                pass

        # Helper to find relevant excerpt from actual section text
        def _get_excerpt(section_key: str, default_text: str) -> str:
            text = sc_sections.get(section_key, "").strip()
            if text:
                return text[:200] + ("..." if len(text) > 200 else "")
            return default_text

        # Map queries to actual available sections
        if any(w in q_lower for w in ["section 4", "experiment", "evaluat", "result", "metric"]):
            sec_name = "experiments" if sc_sections.get("experiments") else ("results" if sc_sections.get("results") else None)
            if sec_name:
                citations.append({
                    "section": f"{sec_name.title()} Section",
                    "page": None,
                    "excerpt": _get_excerpt(sec_name, f"Experimental setup and empirical results in {paper.title}."),
                })
            else:
                citations.append({
                    "section": "Experimental Findings",
                    "page": None,
                    "excerpt": f"Empirical findings and results as detailed in '{paper.title}'.",
                })

        elif any(w in q_lower for w in ["dataset", "data", "benchmark", "corpus"]):
            if sc_sections.get("dataset"):
                citations.append({
                    "section": "Dataset Section",
                    "page": None,
                    "excerpt": _get_excerpt("dataset", f"Dataset details for '{paper.title}'."),
                })
            else:
                citations.append({
                    "section": "Dataset & Evaluation Scope",
                    "page": None,
                    "excerpt": f"Data sources and evaluation materials described in '{paper.title}'.",
                })

        elif any(w in q_lower for w in ["model", "method", "algorithm", "architecture", "proposed"]):
            sec_name = "methodology" if sc_sections.get("methodology") else ("introduction" if sc_sections.get("introduction") else None)
            if sec_name:
                citations.append({
                    "section": f"{sec_name.title()} Section",
                    "page": None,
                    "excerpt": _get_excerpt(sec_name, f"Methodological formulation and design in '{paper.title}'."),
                })
            else:
                citations.append({
                    "section": "Methodology",
                    "page": None,
                    "excerpt": f"Methodological approach proposed in '{paper.title}'.",
                })

        elif any(w in q_lower for w in ["limit", "gap", "future", "improve", "discuss"]):
            sec_name = "future_work" if sc_sections.get("future_work") else ("discussion" if sc_sections.get("discussion") else "conclusion")
            citations.append({
                "section": f"{sec_name.replace('_', ' ').title()} Section",
                "page": None,
                "excerpt": _get_excerpt(sec_name, f"Discussion of limitations and future directions in '{paper.title}'."),
            })

        else:
            abstract_excerpt = paper.abstract[:200] + "..." if paper.abstract else f"Abstract and core overview of '{paper.title}'."
            citations.append({
                "section": "Abstract",
                "page": 1 if (paper.page_count and paper.page_count > 0) else None,
                "excerpt": abstract_excerpt,
            })

        return citations

    async def generate_verified_response(
        self, paper: Paper, history: List[Dict[str, str]], user_message: str, depth: str = "auto"
    ) -> Tuple[str, List[Dict[str, Any]], VerifiedAnswerPayload]:
        """
        Full Hallucination Reduction Pipeline (Modules 1-7):
        1. Evidence-grounded RAG chunk retrieval
        2. Reusable Anti-Hallucination Prompting
        3. Claim-level verification
        4. Citation validation
        5. Evidence-based confidence filtering & abstention
        6. Pydantic VerifiedAnswerPayload validation
        """
        q_clean = user_message.strip()
        mode_config = task_classifier.classify_query(q_clean, user_depth=depth)

        retrieved_chunks = context_retriever.retrieve_chunks(paper, q_clean, top_k=5, min_score=0.0)
        retrieved_context, retrieved_citations = context_retriever.retrieve_relevant_context(
            paper, q_clean, top_k=4, max_chars=8000
        )

        system_instructions = AntiHallucinationPromptBuilder.build_system_prompt(
            paper_title=paper.title,
            retrieved_context=retrieved_context,
            mode_name=mode_config["mode"],
            mode_instruction=mode_config["instruction"],
            mode_suffix=mode_config["system_suffix"],
        )

        try:
            messages = [{"role": "system", "content": system_instructions}]
            for msg in history[-10:]:
                messages.append({"role": msg["role"], "content": msg["content"]})
            messages.append({"role": "user", "content": user_message})

            llm_answer = await ai_service.generate_chat_completion(
                messages=messages,
                temperature=0.2,
                max_tokens=mode_config["target_tokens"],
            )
            raw_answer = llm_answer if llm_answer else self._generate_fallback_response(q_clean, paper, mode_config=mode_config)
        except Exception as e:
            logger.warning(f"Chat completion call exception: {str(e)}. Generating fallback response.")
            raw_answer = self._generate_fallback_response(q_clean, paper, mode_config=mode_config)

        detected_citations = self._detect_source_citations(paper, user_message, raw_answer)
        candidate_citations = retrieved_citations if retrieved_citations else detected_citations

        # Separate optional labeled external-knowledge section so paper claims are verified strictly
        paper_part = raw_answer
        external_part = ""
        ext_match = re.search(r"(?im)^\s*(?:#+\s*)?(\*{0,2}Additional Context\s*\(External Knowledge\)\s*:?\*{0,2})", raw_answer)
        if ext_match:
            paper_part = raw_answer[: ext_match.start()].strip()
            external_part = raw_answer[ext_match.start() :].strip()

        # Module 3: Claim-level verification (strictly on paper-grounded portion)
        claim_report = claim_verifier.verify_answer_claims(paper_part or raw_answer, retrieved_chunks)

        # Module 4: Citation verification
        cit_report = citation_verifier.verify_citations(candidate_citations, paper, retrieved_chunks)
        valid_citations = cit_report["valid_citations"]

        # Modules 5 & 6: Confidence filtering & abstention
        filter_report = confidence_filter.evaluate_and_filter(
            raw_answer=paper_part or raw_answer,
            chunks=retrieved_chunks,
            claim_report=claim_report,
            citation_report=cit_report,
        )

        final_answer = filter_report["final_answer"]
        if external_part:
            final_answer = f"{final_answer}\n\n{external_part}".strip()
        supporting_evidence = [
            ch["text"][:220] + ("..." if len(ch["text"]) > 220 else "")
            for ch in retrieved_chunks[:3]
            if ch.get("text")
        ]

        # Module 7: Pydantic structured output validation
        verified_payload = VerifiedAnswerPayload.model_validate(
            {
                "question": q_clean,
                "generated_answer": final_answer,
                "claims": claim_report["claims"],
                "supporting_evidence": supporting_evidence,
                "citation": valid_citations,
                "verification_status": filter_report["verification_status"],
                "evidence_coverage": claim_report["evidence_coverage"],
                "warnings": filter_report["warnings"],
                "abstention_status": filter_report["abstention_status"],
            }
        )

        return final_answer, valid_citations, verified_payload

    async def generate_response(
        self, paper: Paper, history: List[Dict[str, str]], user_message: str, depth: str = "auto"
    ) -> Tuple[str, List[Dict[str, Any]]]:
        """Backward-compatible wrapper returning (answer, citations)."""
        answer, citations, _ = await self.generate_verified_response(
            paper=paper, history=history, user_message=user_message, depth=depth
        )
        return answer, citations

    def _generate_fallback_response(self, query: str, paper: Paper, mode_config: Optional[Dict[str, Any]] = None) -> str:
        """
        Generates structured fallback answers grounded in actual paper metadata and parsed text.
        Transparently declares offline heuristic status without inventing unsupported domain details.
        Adapts answer format to mode_config if provided.
        """
        q_lower = query.lower()
        mode_name = mode_config.get("mode") if mode_config else "detailed_explanation"

        # Parse stored structured content & AI analysis if available
        sc_sections = {}
        if paper.structured_content:
            try:
                sc_data = json.loads(paper.structured_content)
                sc_sections = sc_data.get("sections", {})
            except Exception:
                pass

        ai_data = {}
        if paper.ai_analysis:
            try:
                ai_data = json.loads(paper.ai_analysis)
            except Exception:
                pass

        abstract_text = paper.abstract or sc_sections.get("abstract", "") or "No abstract text available for this paper."
        header_notice = "> **Notice:** *Generating response in offline heuristic mode based on available paper metadata and extracted sections.*"

        if "explain this paper" in q_lower or "explain paper" in q_lower:
            summary = ai_data.get("executive_summary") or abstract_text
            methods = sc_sections.get("methodology") or ai_data.get("methodology") or "Methodological details as presented in the paper text."
            if len(methods) > 400:
                methods = methods[:400] + "..."

            contribs = ai_data.get("novel_contributions") or [
                f"Core methodological insights from '{paper.title}'",
                "Empirical evaluation and analysis documented in publication",
            ]
            contrib_str = "\n".join([f"- {c}" for c in contribs])

            return (
                f"{header_notice}\n\n"
                f"### Comprehensive Analysis of **{paper.title}**\n\n"
                f"**Metadata Overview:**\n"
                f"- **Authors:** {paper.authors or 'Unknown Authors'}\n"
                f"- **Journal / Conference:** {paper.journal or paper.conference or 'Academic Publication'} ({paper.publication_year or 'N/A'})\n"
                f"- **DOI:** {paper.doi or 'Not specified'}\n\n"
                f"#### Executive Summary\n"
                f"{summary}\n\n"
                f"#### Core Methodology\n"
                f"{methods}\n\n"
                f"#### Novel Contributions & Insights\n"
                f"{contrib_str}"
            )

        if "section 4" in q_lower or "experiment" in q_lower or "evaluat" in q_lower:
            exp_text = (
                sc_sections.get("experiments")
                or sc_sections.get("results")
                or ai_data.get("results")
                or "Experimental setup and empirical results as documented in the publication sections."
            )
            if len(exp_text) > 500:
                exp_text = exp_text[:500] + "..."

            return (
                f"{header_notice}\n\n"
                f"### Experimental Setup, Benchmarks & Results for **{paper.title}**\n\n"
                f"#### Section Findings & Excerpt\n"
                f"{exp_text}\n\n"
                f"#### Evaluation Notes:\n"
                f"- For detailed tables and quantitative significance tests, please refer directly to the paper's experimental sections."
            )

        if "dataset" in q_lower or "data" in q_lower:
            data_info = (
                sc_sections.get("dataset")
                or ai_data.get("dataset_analysis")
                or f"The research in **{paper.title}** describes its datasets and corpus preparation in the methodology and experimental sections."
            )
            if len(data_info) > 500:
                data_info = data_info[:500] + "..."

            return (
                f"{header_notice}\n\n"
                f"### Dataset & Benchmark Specifications for **{paper.title}**\n\n"
                f"{data_info}"
            )

        if "model" in q_lower or "proposed" in q_lower or "method" in q_lower:
            model_info = (
                sc_sections.get("methodology")
                or ai_data.get("methodology")
                or f"The paper proposes the methodology and system architecture described in '{paper.title}'."
            )
            if len(model_info) > 600:
                model_info = model_info[:600] + "..."

            return (
                f"{header_notice}\n\n"
                f"### Model Architecture & Methodology: **{paper.title}**\n\n"
                f"{model_info}"
            )

        if "limitation" in q_lower or "improvement" in q_lower or "future" in q_lower or "gap" in q_lower:
            discussion_text = (
                sc_sections.get("future_work")
                or sc_sections.get("discussion")
                or sc_sections.get("conclusion")
                or ""
            )
            gaps = ai_data.get("research_gap") or (discussion_text[:300] + "..." if discussion_text else "Identified challenges and limitations as described in the paper.")
            futures = ai_data.get("future_scope") or (discussion_text[300:600] + "..." if len(discussion_text) > 300 else "Future research avenues suggested by the authors.")

            return (
                f"{header_notice}\n\n"
                f"### Limitations & Future Scope: **{paper.title}**\n\n"
                f"#### Literature Gaps & Limitations:\n"
                f"{gaps}\n\n"
                f"#### Proposed Future Directions:\n"
                f"{futures}"
            )

        return (
            f"{header_notice}\n\n"
            f"### Overview of **{paper.title}**\n\n"
            f"{abstract_text}"
        )


chat_service = ChatService()

