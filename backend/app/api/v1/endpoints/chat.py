import json
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.api.v1.endpoints.users import get_current_user
from app.core.database import get_db
from app.models.chat import ChatMessage, ChatSession
from app.models.user import User
from app.schemas.chat import (
    AttributionPayload,
    ChatMessageCreate,
    ChatMessageResponse,
    ChatSessionCreate,
    ChatSessionResponse,
    CitationSource,
    VerifiedAnswerPayload,
)
from app.services.chat_engine.attribution_service import attribution_service
from app.services.chat_engine.chat_service import chat_service
from app.services.paper_service import get_paper_by_id

router = APIRouter()


@router.post(
    "/sessions",
    response_model=ChatSessionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new research chat session for a paper",
)
def create_chat_session(
    session_in: ChatSessionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    paper = get_paper_by_id(db, paper_id=session_in.paper_id, user_id=current_user.id)
    if not paper:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Research paper not found.",
        )

    title = session_in.title or f"Discussion: {paper.title[:50]}"
    session = ChatSession(
        user_id=current_user.id,
        paper_id=paper.id,
        title=title,
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


@router.get(
    "/sessions",
    response_model=List[ChatSessionResponse],
    summary="List current user's research chat sessions",
)
def list_chat_sessions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    sessions = (
        db.query(ChatSession)
        .filter(ChatSession.user_id == current_user.id)
        .order_by(ChatSession.updated_at.desc())
        .all()
    )
    return sessions


@router.get(
    "/sessions/{session_id}/messages",
    response_model=List[ChatMessageResponse],
    summary="Get conversation message history for a chat session",
)
def get_session_messages(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    session = (
        db.query(ChatSession)
        .filter(ChatSession.id == session_id, ChatSession.user_id == current_user.id)
        .first()
    )
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat session not found.",
        )

    messages = (
        db.query(ChatMessage)
        .filter(ChatMessage.session_id == session.id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )

    response_list = []
    for msg in messages:
        citations_list = []
        if msg.citations:
            try:
                raw_cits = json.loads(msg.citations)
                citations_list = [CitationSource.model_validate(c) for c in raw_cits]
            except Exception:
                pass

        parsed_verification = None
        if getattr(msg, "verification_json", None):
            try:
                parsed_verification = VerifiedAnswerPayload.model_validate_json(msg.verification_json)
            except Exception:
                pass

        parsed_attribution = None
        if getattr(msg, "attribution_json", None):
            try:
                parsed_attribution = AttributionPayload.model_validate_json(msg.attribution_json)
            except Exception:
                pass

        response_list.append(
            ChatMessageResponse(
                id=msg.id,
                session_id=msg.session_id,
                role=msg.role,
                content=msg.content,
                mode=getattr(msg, "mode", None) or "legacy",
                citations=citations_list,
                verification=parsed_verification,
                attribution=parsed_attribution,
                created_at=msg.created_at,
            )
        )

    return response_list


@router.get(
    "/papers/{paper_id}/context-budget",
    summary="Check extracted paragraphs and Quality Mode (C3) context budget for a paper",
)
def get_paper_context_budget(
    paper_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    paper = get_paper_by_id(db, paper_id=paper_id, user_id=current_user.id)
    if not paper:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Research paper not found.",
        )
    return attribution_service.get_context_budget_status(paper=paper)


@router.post(
    "/sessions/{session_id}/send",
    response_model=ChatMessageResponse,
    summary="Send user message and receive AI Assistant response with paper source citations",
)
async def send_chat_message(
    session_id: int,
    message_in: ChatMessageCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    session = (
        db.query(ChatSession)
        .filter(ChatSession.id == session_id, ChatSession.user_id == current_user.id)
        .first()
    )
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat session not found.",
        )

    paper = get_paper_by_id(db, paper_id=session.paper_id, user_id=current_user.id)
    if not paper:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Associated research paper not found.",
        )

    selected_mode = getattr(message_in, "mode", None) or "legacy"

    # 1. Save User Message
    user_msg = ChatMessage(
        session_id=session.id,
        role="user",
        content=message_in.content,
        mode=selected_mode,
    )
    db.add(user_msg)
    db.commit()

    # 2. Dispatch according to selected methodology mode
    verified_payload = None
    attribution_payload = None

    if selected_mode in ("quality", "efficient"):
        answer, citations, attr_dict = await attribution_service.answer_question(
            paper=paper,
            question=message_in.content,
            mode=selected_mode,
            current_user_id=current_user.id,
        )
        attribution_payload = AttributionPayload.model_validate(attr_dict)
        assistant_msg = ChatMessage(
            session_id=session.id,
            role="assistant",
            content=answer,
            mode=selected_mode,
            citations=json.dumps(citations, ensure_ascii=False),
            verification_json="",
            attribution_json=attribution_payload.model_dump_json(),
        )
    else:
        history_msgs = (
            db.query(ChatMessage)
            .filter(ChatMessage.session_id == session.id)
            .order_by(ChatMessage.created_at.asc())
            .all()
        )
        history_payload = [
            {"role": m.role, "content": m.content} for m in history_msgs
        ]

        answer, citations, verified_payload = await chat_service.generate_verified_response(
            paper=paper,
            history=history_payload,
            user_message=message_in.content,
            depth=getattr(message_in, "depth", "auto") or "auto",
        )
        assistant_msg = ChatMessage(
            session_id=session.id,
            role="assistant",
            content=answer,
            mode="legacy",
            citations=json.dumps(citations, ensure_ascii=False),
            verification_json=verified_payload.model_dump_json(),
            attribution_json="",
        )

    db.add(assistant_msg)
    db.commit()
    db.refresh(assistant_msg)

    parsed_citations = [CitationSource.model_validate(c) for c in citations]

    return ChatMessageResponse(
        id=assistant_msg.id,
        session_id=assistant_msg.session_id,
        role=assistant_msg.role,
        content=assistant_msg.content,
        mode=selected_mode,
        citations=parsed_citations,
        verification=verified_payload,
        attribution=attribution_payload,
        created_at=assistant_msg.created_at,
    )


@router.delete(
    "/sessions/{session_id}",
    status_code=status.HTTP_200_OK,
    summary="Delete a chat session and message history",
)
def delete_chat_session(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    session = (
        db.query(ChatSession)
        .filter(ChatSession.id == session_id, ChatSession.user_id == current_user.id)
        .first()
    )
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat session not found.",
        )

    db.delete(session)
    db.commit()
    return {"message": "Chat session deleted successfully."}
