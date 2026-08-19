"""
API Endpoints for Subtitle and Book Content Ingestion.
"""

from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from sqlalchemy.orm import Session
from backend.app.core.db import get_db
from backend.app.models.schemas import IngestResult, IngestTextRequest
from backend.app.services.ingestion_service import IngestionService
from backend.app.core.timeline import tv_to_timeline_index

router = APIRouter(prefix="/ingest", tags=["Ingestion Pipeline"])


@router.post("/text", response_model=IngestResult)
def ingest_text_passage(
    payload: IngestTextRequest,
    db: Session = Depends(get_db)
):
    """Ingests raw text passage with timeline_index metadata."""
    return IngestionService.ingest_text_chunk(
        db=db,
        work_id=payload.work_id,
        timeline_index=payload.timeline_index,
        source_label=payload.source_label,
        content=payload.content,
        summary=payload.summary or ""
    )


@router.post("/subtitle")
def ingest_subtitle_file(
    work_id: str = Form(...),
    season: int = Form(...),
    episode: int = Form(...),
    source_label: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """
    Ingests an SRT subtitle file:
    Parses timestamped dialogues, chunks into 5-minute blocks, calculates timeline_indexes,
    and runs structured fact extraction.
    """
    try:
        content_bytes = file.file.read()
        srt_text = content_bytes.decode("utf-8", errors="ignore")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to read file: {str(e)}")

    sub_blocks = IngestionService.parse_srt_subtitles(srt_text)
    if not sub_blocks:
        raise HTTPException(status_code=400, detail="Invalid SRT subtitle format or empty file.")

    # Group into 5-minute chunks
    chunks_created = 0
    buffer_text = []
    
    for i, (ts, text) in enumerate(sub_blocks):
        buffer_text.append(text)
        if len(buffer_text) >= 10 or i == len(sub_blocks) - 1:
            chunk_content = " ".join(buffer_text)
            timeline_idx = tv_to_timeline_index(season=season, episode=episode, minute=(i * 2) % 60)
            
            IngestionService.ingest_text_chunk(
                db=db,
                work_id=work_id,
                timeline_index=timeline_idx,
                source_label=f"{source_label} (Block {chunks_created + 1})",
                content=chunk_content
            )
            chunks_created += 1
            buffer_text = []

    return {
        "status": "success",
        "work_id": work_id,
        "season": season,
        "episode": episode,
        "subtitles_processed": len(sub_blocks),
        "chunks_created": chunks_created
    }
