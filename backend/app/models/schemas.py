"""
Pydantic Schemas for API Requests, Responses, and Ingestion Payloads.
"""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, ConfigDict


# --- Work Schemas ---
class WorkOut(BaseModel):
    id: str
    title: str
    type: str
    description: Optional[str] = None
    max_timeline_index: int

    model_config = ConfigDict(from_attributes=True)


# --- Entity & Fact Schemas ---
class TemporalFactOut(BaseModel):
    attribute_name: str
    attribute_value: str
    valid_from: int
    valid_to: Optional[int] = None
    source_label: Optional[str] = None
    is_active: bool = True
    status_phase: Optional[str] = None


class EntityProfileOut(BaseModel):
    id: str
    work_id: str
    name: str
    type: str
    category: Optional[str] = None
    faction: Optional[str] = None
    avatar_url: Optional[str] = None
    timeline_position: Dict[str, Any]
    attributes: Dict[str, str]
    current_status: Optional[str] = None
    biography: Optional[str] = None
    biography_chapters: List[Dict[str, Any]] = []
    chronicle: List[TemporalFactOut] = []
    facts_timeline: List[TemporalFactOut] = []


class EntityListItem(BaseModel):
    id: str
    name: str
    type: str  # character, location, artifact, beast
    category: Optional[str] = None
    faction: Optional[str] = None
    avatar_url: Optional[str] = None
    current_summary: str
    first_appeared: Optional[str] = None
    latest_event_label: Optional[str] = None
    appearances_count: int = 1
    debut_season: Optional[int] = None


# --- Search & RAG Schemas ---
class SearchRequest(BaseModel):
    work_id: str
    query: str
    timeline_index: int
    top_k: int = Field(default=15, ge=1, le=30)


class SearchSourceChunk(BaseModel):
    id: str
    source_label: str
    timeline_index: int
    content: str
    summary: Optional[str] = None
    score: float


class SearchResponse(BaseModel):
    query: str
    timeline_index: int
    timeline_label: str
    answer: str
    cited_sources: List[SearchSourceChunk]
    guardrail_passed: bool
    guardrail_notes: Optional[str] = None


# --- Ingestion Schemas ---
class RawFactExtraction(BaseModel):
    entity_name: str
    entity_type: str  # character, location, faction, item
    attribute_name: str  # status, title, location, biography, allegiance
    attribute_value: str
    valid_from_label: str  # e.g., "S01E01"


class IngestTextRequest(BaseModel):
    work_id: str
    timeline_index: int
    source_label: str
    content: str
    summary: Optional[str] = None


class IngestResult(BaseModel):
    work_id: str
    chunk_id: str
    timeline_index: int
    extracted_facts_count: int
    facts: List[RawFactExtraction]
