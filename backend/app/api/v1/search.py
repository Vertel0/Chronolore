"""
API Endpoints for Anti-Spoiler RAG Search and Q&A.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from backend.app.core.db import get_db
from backend.app.models.schemas import SearchRequest, SearchResponse
from backend.app.services.rag_service import RAGService

router = APIRouter(prefix="/search", tags=["Search & RAG"])


@router.post("", response_model=SearchResponse)
def anti_spoiler_search(
    payload: SearchRequest,
    db: Session = Depends(get_db)
):
    """
    Executes anti-spoiler vector search + LLM Q&A.
    Guarantees no source chunk or lore detail past payload.timeline_index is revealed.
    """
    return RAGService.search_and_answer(
        db=db,
        work_id=payload.work_id,
        query=payload.query,
        timeline_index=payload.timeline_index,
        top_k=payload.top_k
    )
