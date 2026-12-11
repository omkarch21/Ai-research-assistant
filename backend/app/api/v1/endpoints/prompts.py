import json
from typing import Dict, List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.api.v1.endpoints.users import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.services.paper_service import get_paper_by_id, parse_and_store_paper_content
from app.services.prompt_framework.prompt_manager import prompt_manager
from app.services.prompt_framework.schemas import (
    PromptChainRequest,
    PromptChainResult,
    PromptExecuteRequest,
    PromptExecutionResult,
    PromptMetadataSchema,
)

router = APIRouter()


def _build_paper_prompt_inputs(db: Session, paper) -> Dict[str, str]:
    """Auto-parses PDF if needed and extracts rich section content for prompt execution/chaining."""
    if not paper.structured_content and getattr(paper, "file_path", None):
        try:
            parse_and_store_paper_content(db, paper)
        except Exception:
            pass

    section_parts = []
    methodology_parts = []
    non_ref_len = 0
    if paper.structured_content:
        try:
            parsed = json.loads(paper.structured_content)
            sections = parsed.get("sections", {}) if isinstance(parsed, dict) else {}
            if isinstance(sections, dict):
                for sec_name, sec_text in sections.items():
                    if sec_name.lower() == "references":
                        continue
                    if isinstance(sec_text, str) and sec_text.strip():
                        non_ref_len += len(sec_text.strip())
                        section_parts.append(f"[{sec_name.upper()}]\n{sec_text.strip()}")
                        if any(k in sec_name.lower() for k in ("method", "approach", "model", "architecture", "experiment")):
                            methodology_parts.append(sec_text.strip())
            if not section_parts and isinstance(parsed, dict) and parsed.get("raw_text"):
                raw_t = str(parsed["raw_text"]).strip()
                non_ref_len += len(raw_t)
                section_parts.append(raw_t)
        except Exception:
            raw_s = str(paper.structured_content).strip()
            non_ref_len += len(raw_s)
            section_parts.append(raw_s)

    # If section extractor missed main body (e.g., IEEE Roman-numeral headers), read pages directly
    if non_ref_len < 500 and getattr(paper, "file_path", None):
        try:
            from app.services.pdf_engine.pdfplumber_parser import PdfPlumberParser

            pages = PdfPlumberParser().extract_pages_text(paper.file_path)
            if pages:
                full_pdf_text = "\n\n".join(f"[Page {pg}]\n{txt}" for pg, txt in pages if txt)
                ref_idx = full_pdf_text.rfind("\nREFERENCES\n")
                if ref_idx > 1000:
                    full_pdf_text = full_pdf_text[:ref_idx]
                section_parts = [full_pdf_text]
        except Exception:
            pass

    base_abs = (paper.abstract or "").strip()
    combined_context = "\n\n".join([p for p in ([base_abs] + section_parts) if p])
    return {
        "title": paper.title,
        "abstract": combined_context[:45000],
        "authors": paper.authors or "",
        "keywords": paper.keywords or "",
        "journal": paper.journal or "",
        "methodology_text": ("\n\n".join(methodology_parts) or combined_context)[:15000],
    }


@router.get(
    "",
    response_model=List[PromptMetadataSchema],
    summary="List all registered reusable prompt classes, versioning, and template signatures",
)
def list_prompts():
    return prompt_manager.list_prompts()


@router.post(
    "/execute",
    response_model=PromptExecutionResult,
    summary="Execute an independent structured prompt class with schema validation and telemetry logging",
)
async def execute_prompt_endpoint(
    req: PromptExecuteRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    input_data = dict(req.input_data)

    # If paper_id provided, fetch paper title/abstract to enrich context
    if req.paper_id:
        paper = get_paper_by_id(db, paper_id=req.paper_id, user_id=current_user.id)
        if not paper:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Research paper not found.",
            )
        paper_ctx = _build_paper_prompt_inputs(db, paper)
        for k, v in paper_ctx.items():
            input_data.setdefault(k, v)

    try:
        result = await prompt_manager.execute_prompt(
            name=req.prompt_name, input_data=input_data, version=req.version
        )
        return result
    except KeyError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )


@router.post(
    "/chain",
    response_model=PromptChainResult,
    summary="Execute a multi-prompt chaining pipeline where output of step N enriches input of step N+1",
)
async def chain_prompts_endpoint(
    req: PromptChainRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not req.prompt_names or len(req.prompt_names) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one prompt name is required for chaining.",
        )

    initial_input = dict(req.initial_input)

    if req.paper_id:
        paper = get_paper_by_id(db, paper_id=req.paper_id, user_id=current_user.id)
        if not paper:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Research paper not found.",
            )
        paper_ctx = _build_paper_prompt_inputs(db, paper)
        for k, v in paper_ctx.items():
            initial_input.setdefault(k, v)

    try:
        chain_result = await prompt_manager.chain_prompts(
            prompt_names=req.prompt_names, initial_input=initial_input
        )
        return chain_result
    except KeyError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
