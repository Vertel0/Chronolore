"""
Ingestion Service: Parses subtitle (.srt/.vtt) & book files, chunks them by timeline_index,
extracts structured temporal facts, and inserts them into the database.
"""

import json
import re
import uuid
from typing import List, Dict, Any, Tuple
from sqlalchemy.orm import Session
from backend.app.models.domain import LoreChunk, Entity, EntityFact, Work
from backend.app.models.schemas import IngestResult, RawFactExtraction
from backend.app.services.rag_service import simple_embedding


class IngestionService:
    @staticmethod
    def parse_srt_subtitles(srt_content: str) -> List[Tuple[str, str]]:
        """
        Parses raw SRT file into timestamped text blocks.
        Returns list of (timestamp_str, text_content).
        """
        blocks = srt_content.strip().split("\n\n")
        results = []
        
        for block in blocks:
            lines = [l.strip() for l in block.split("\n") if l.strip()]
            if len(lines) >= 3:
                timestamp = lines[1]
                text = " ".join(lines[2:])
                results.append((timestamp, text))
                
        return results

    @classmethod
    def ingest_text_chunk(
        cls,
        db: Session,
        work_id: str,
        timeline_index: int,
        source_label: str,
        content: str,
        summary: str = ""
    ) -> IngestResult:
        """
        Ingests a text chunk (e.g. from an episode or chapter):
        1. Ensures Work exists.
        2. Creates LoreChunk with vector embedding.
        3. Extracts structured entities and temporal facts from text.
        4. Updates database.
        """
        work = db.query(Work).filter(Work.id == work_id).first()
        if not work:
            work = Work(id=work_id, title=work_id.title(), type="tv", description="Ingested Work", max_timeline_index=timeline_index)
            db.add(work)
        elif timeline_index > work.max_timeline_index:
            work.max_timeline_index = timeline_index

        # Create LoreChunk
        chunk_id = f"chunk_{uuid.uuid4().hex[:8]}"
        vec = simple_embedding(content)
        
        chunk = LoreChunk(
            id=chunk_id,
            work_id=work_id,
            timeline_index=timeline_index,
            source_label=source_label,
            content=content,
            summary=summary or content[:150] + "...",
            embedding_json=json.dumps(vec.tolist())
        )
        db.add(chunk)

        # AI Information Extraction Pipeline (Structured Extraction)
        extracted_facts = cls._extract_facts_from_text(content, source_label, timeline_index)

        for fact_item in extracted_facts:
            # Check or create entity
            entity_id = f"{work_id}_{re.sub(r'[^a-zA-Z0-9_]', '_', fact_item.entity_name.lower())}"
            entity = db.query(Entity).filter(Entity.id == entity_id).first()
            if not entity:
                entity = Entity(
                    id=entity_id,
                    work_id=work_id,
                    name=fact_item.entity_name,
                    type=fact_item.entity_type
                )
                db.add(entity)

            # Insert EntityFact
            fact_record = EntityFact(
                entity_id=entity_id,
                attribute_name=fact_item.attribute_name,
                attribute_value=fact_item.attribute_value,
                valid_from_timeline_index=timeline_index,
                valid_to_timeline_index=None,
                source_label=source_label
            )
            db.add(fact_record)

        db.commit()

        return IngestResult(
            work_id=work_id,
            chunk_id=chunk_id,
            timeline_index=timeline_index,
            extracted_facts_count=len(extracted_facts),
            facts=extracted_facts
        )

    @classmethod
    def _extract_facts_from_text(cls, content: str, source_label: str, timeline_index: int) -> List[RawFactExtraction]:
        """
        Extracts structured temporal facts from text content.
        Can use LLM JSON Mode or Regex/NLP Heuristic extractor.
        """
        facts = []
        
        # Regex heuristic pattern for character entity detection in transcript:
        # e.g., "Jon Snow arrives at Castle Black" or "Ned Stark executed at King's Landing"
        patterns = [
            (r'([A-Z][a-z]+ [A-Z][a-z]+) (is in|arrives at|located in) ([A-Z][a-z]+)', 'location'),
            (r'([A-Z][a-z]+ [A-Z][a-z]+) (is named|appointed as|becomes) ([A-Za-z ]+)', 'title'),
            (r'([A-Z][a-z]+ [A-Z][a-z]+) (dies|is executed|killed by) ([A-Za-z ]+)', 'status')
        ]

        for pattern, attr in patterns:
            matches = re.findall(pattern, content)
            for match in matches:
                name = match[0]
                val = " ".join(match[1:])
                facts.append(
                    RawFactExtraction(
                        entity_name=name,
                        entity_type="character",
                        attribute_name=attr,
                        attribute_value=val,
                        valid_from_label=source_label
                    )
                )

        return facts
