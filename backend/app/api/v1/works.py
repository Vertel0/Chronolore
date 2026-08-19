"""
API Endpoints for Works (TV Shows, Books, Movie Universes) and Episode Timelines.
"""

from typing import List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import select, distinct
from backend.app.core.db import get_db
from backend.app.models.domain import Work, LoreChunk, EntityFact
from backend.app.models.schemas import WorkOut
from backend.app.core.timeline import parse_timeline_index

router = APIRouter(prefix="/works", tags=["Works"])


@router.get("", response_model=List[WorkOut])
def get_works(db: Session = Depends(get_db)):
    """Returns list of registered universe works."""
    return db.query(Work).all()


@router.get("/{work_id}/episodes")
def get_work_episodes(work_id: str, db: Session = Depends(get_db)):
    """
    Returns ordered list of discrete timeline episodes/chapters registered for a work.
    Used by the frontend slider to bind steps to actual episodes.
    """
    work = db.query(Work).filter(Work.id == work_id).first()
    if not work:
        raise HTTPException(status_code=404, detail="Work not found")

    # Query distinct timeline_indexes from chunks and facts
    chunk_indices = db.scalars(
        select(LoreChunk.timeline_index)
        .where(LoreChunk.work_id == work_id)
        .distinct()
    ).all()

    fact_indices = db.scalars(
        select(EntityFact.valid_from_timeline_index)
        .distinct()
    ).all()

    all_indices = sorted(list(set(chunk_indices + fact_indices)))

    episodes = []
    seen_labels = set()

    for idx in all_indices:
        if idx == 0:
            continue
        info = parse_timeline_index(idx, work.type)
        if work.type == "tv":
            ep_label = f"S{info['season']:02d}E{info['episode']:02d}"
            end_index = (info['season'] * 10_000_000) + (info['episode'] * 100_000) + 99_999
        else:
            ep_label = f"Book {info['volume']} Ch {info['chapter']}"
            end_index = (info['volume'] * 10_000_000) + (info['chapter'] * 100_000) + 99_999
        
        if ep_label not in seen_labels:
            seen_labels.add(ep_label)
            episodes.append({
                "timeline_index": end_index,
                "label": ep_label,
                "season": info.get("season", 1),
                "episode": info.get("episode", 1),
                "volume": info.get("volume", 1),
                "chapter": info.get("chapter", 1)
            })

    return {
        "work_id": work_id,
        "title": work.title,
        "type": work.type,
        "total_episodes": len(episodes),
        "episodes": episodes
    }
