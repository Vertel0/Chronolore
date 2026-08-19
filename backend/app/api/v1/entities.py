"""
API Endpoints for Temporal Entities, Lore, and Dynamic Chronicles.
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from backend.app.core.db import get_db
from backend.app.services.lore_service import LoreService
from backend.app.models.schemas import EntityProfileOut, EntityListItem

router = APIRouter(prefix="/entities", tags=["Entities & Lore"])


@router.get("/{entity_id}", response_model=EntityProfileOut)
def get_entity_profile(
    entity_id: str,
    timeline_index: int = Query(..., description="User progress timeline index (e.g. 10090000 for S01E09)"),
    db: Session = Depends(get_db)
):
    """
    Returns the entity profile and complete Dynamic Story Chronicle
    strictly reconstructed up to the requested timeline_index.
    """
    profile = LoreService.get_entity_profile(db=db, entity_id=entity_id, timeline_index=timeline_index)
    if not profile:
        raise HTTPException(status_code=404, detail="Entity not found")
    return profile


@router.get("/work/{work_id}", response_model=List[EntityListItem])
def list_work_entities(
    work_id: str,
    timeline_index: int = Query(..., description="User progress timeline index (e.g. 10100000)"),
    type: Optional[str] = Query(None, description="Filter by type: 'character', 'location', 'artifact', 'beast'"),
    category: Optional[str] = Query(None, description="Filter by category: 'weapons', 'books', 'poisons', 'relics', 'plot_items', 'nobility', 'warriors', 'castles', etc."),
    faction: Optional[str] = Query(None, description="Filter by faction: 'stark', 'lannister', 'targaryen', 'baratheon', 'night_watch', 'bolton', 'braavos', etc."),
    min_appearances: int = Query(1, ge=1, description="Minimum number of facts/appearances up to current timeline index (e.g. 2 for recurring entities)"),
    debut_season: Optional[int] = Query(None, ge=1, le=8, description="Filter by debut season (1..8)"),
    q: Optional[str] = Query(None, description="Search query string matching name or current summary"),
    db: Session = Depends(get_db)
):
    """
    Lists all entities for a work visible at timeline_index,
    with rich anti-spoiler filters:
    - type: 'character', 'location', 'artifact', 'beast'
    - category: 'weapons', 'books', 'poisons', 'relics', 'plot_items', etc.
    - faction: 'stark', 'lannister', 'targaryen', 'baratheon', 'night_watch', etc.
    - min_appearances: show only entities with >= N appearances up to this moment (e.g. 2 for recurring)
    - debut_season: season when entity debuted (1..8)
    - q: search keyword
    """
    return LoreService.list_entities_for_work(
        db=db,
        work_id=work_id,
        timeline_index=timeline_index,
        entity_type=type,
        category=category,
        faction=faction,
        min_appearances=min_appearances,
        debut_season=debut_season,
        q=q
    )
