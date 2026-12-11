import json
import os
import shutil
import uuid
from pathlib import Path
from typing import List, Optional, Tuple
from fastapi import UploadFile
from sqlalchemy import or_, desc
from sqlalchemy.orm import Session
from app.core.logging_config import logger
from app.models.paper import Paper
from app.models.user import User
from app.schemas.paper import PaperUpdate
from app.services.ai_engine.ai_service import ai_service
from app.services.metadata_extractor import extract_pdf_metadata
from app.services.pdf_engine.engine import pdf_engine

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


def save_uploaded_paper(
    db: Session, user: User, upload_file: UploadFile
) -> Paper:
    original_filename = upload_file.filename or "paper.pdf"
    ext = os.path.splitext(original_filename)[1] or ".pdf"
    stored_filename = f"{uuid.uuid4().hex}{ext}"
    file_path = UPLOAD_DIR / stored_filename

    with file_path.open("wb") as buffer:
        shutil.copyfileobj(upload_file.file, buffer)

    file_size = file_path.stat().st_size
    extracted = extract_pdf_metadata(str(file_path), original_filename)

    paper = Paper(
        user_id=user.id,
        title=extracted["title"],
        authors=extracted["authors"],
        abstract=extracted["abstract"],
        keywords=extracted["keywords"],
        publication_year=extracted["publication_year"],
        journal=extracted["journal"],
        conference=extracted["conference"],
        doi=extracted["doi"],
        filename=original_filename,
        stored_filename=stored_filename,
        file_path=str(file_path),
        file_size=file_size,
        page_count=extracted["page_count"],
    )

    db.add(paper)
    db.commit()
    db.refresh(paper)

    logger.info(f"Saved paper '{paper.title}' (ID: {paper.id}) for user ID {user.id}")
    return paper


def parse_and_store_paper_content(db: Session, paper: Paper) -> dict:
    structured_data = pdf_engine.process_pdf(paper.file_path)
    paper.structured_content = json.dumps(structured_data, ensure_ascii=False)
    
    meta = structured_data.get("metadata", {})
    if not paper.abstract and meta.get("abstract"):
        paper.abstract = meta.get("abstract")

    db.add(paper)
    db.commit()
    db.refresh(paper)
    return structured_data


async def run_ai_analysis_for_paper(db: Session, paper: Paper) -> dict:
    """
    Executes the Async AI Analysis Engine, generates 17 scientific literature insights,
    and caches structured JSON in DB. Uses parsed PDF sections when available.
    """
    if not paper.structured_content and paper.file_path and os.path.exists(paper.file_path):
        try:
            parse_and_store_paper_content(db, paper)
        except Exception as e:
            logger.warning(f"Auto-parse before AI analysis skipped for paper {paper.id}: {str(e)}")

    full_text_parts = []
    if paper.structured_content:
        try:
            sc = json.loads(paper.structured_content)
            sections = sc.get("sections", {})
            if isinstance(sections, dict):
                for sec_key in [
                    "introduction",
                    "methodology",
                    "dataset",
                    "experiments",
                    "results",
                    "discussion",
                    "conclusion",
                    "future_work",
                ]:
                    sec_val = sections.get(sec_key)
                    if sec_val and isinstance(sec_val, str) and sec_val.strip():
                        full_text_parts.append(f"[{sec_key.replace('_', ' ').upper()}]\n{sec_val.strip()[:1500]}")
        except Exception:
            pass

    full_text = "\n\n".join(full_text_parts)

    analysis_result = await ai_service.analyze_paper_content(
        title=paper.title,
        abstract=paper.abstract or "",
        keywords=paper.keywords or "",
        full_text=full_text,
    )

    paper.ai_analysis = json.dumps(analysis_result, ensure_ascii=False)
    db.add(paper)
    db.commit()
    db.refresh(paper)
    return analysis_result


def get_papers_for_user(
    db: Session,
    user_id: int,
    search: Optional[str] = None,
    year: Optional[int] = None,
    journal: Optional[str] = None,
    page: int = 1,
    limit: int = 12,
) -> Tuple[List[Paper], int, int]:
    query = db.query(Paper).filter(Paper.user_id == user_id)

    if search:
        search_fmt = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Paper.title.ilike(search_fmt),
                Paper.authors.ilike(search_fmt),
                Paper.keywords.ilike(search_fmt),
                Paper.journal.ilike(search_fmt),
                Paper.doi.ilike(search_fmt),
            )
        )

    if year:
        query = query.filter(Paper.publication_year == year)

    if journal:
        query = query.filter(Paper.journal.ilike(f"%{journal}%"))

    total = query.count()
    total_pages = (total + limit - 1) // limit if limit > 0 else 1

    offset = (page - 1) * limit
    papers = query.order_by(desc(Paper.created_at)).offset(offset).limit(limit).all()

    return papers, total, total_pages


def get_paper_by_id(db: Session, paper_id: int, user_id: int) -> Optional[Paper]:
    return db.query(Paper).filter(Paper.id == paper_id, Paper.user_id == user_id).first()


def update_paper_metadata(
    db: Session, paper: Paper, paper_in: PaperUpdate
) -> Paper:
    if paper_in.title is not None:
        paper.title = paper_in.title
    if paper_in.authors is not None:
        paper.authors = paper_in.authors
    if paper_in.abstract is not None:
        paper.abstract = paper_in.abstract
    if paper_in.keywords is not None:
        paper.keywords = paper_in.keywords
    if paper_in.publication_year is not None:
        paper.publication_year = paper_in.publication_year
    if paper_in.journal is not None:
        paper.journal = paper_in.journal
    if paper_in.conference is not None:
        paper.conference = paper_in.conference
    if paper_in.doi is not None:
        paper.doi = paper_in.doi
    if paper_in.structured_content is not None:
        paper.structured_content = paper_in.structured_content
    if paper_in.ai_analysis is not None:
        paper.ai_analysis = paper_in.ai_analysis

    db.add(paper)
    db.commit()
    db.refresh(paper)
    return paper


def delete_paper(db: Session, paper: Paper) -> bool:
    try:
        file_path = Path(paper.file_path)
        if file_path.exists():
            file_path.unlink()
    except Exception as e:
        logger.error(f"Failed to delete file {paper.file_path} from disk: {str(e)}")

    # Delete associated ChatSessions and ChatMessages to prevent IntegrityError
    from app.models.chat import ChatSession, ChatMessage
    sessions = db.query(ChatSession).filter(ChatSession.paper_id == paper.id).all()
    for s in sessions:
        db.query(ChatMessage).filter(ChatMessage.session_id == s.id).delete(synchronize_session=False)
        db.delete(s)

    db.delete(paper)
    db.commit()
    logger.info(f"Deleted paper ID {paper.id} from database and disk.")
    return True
