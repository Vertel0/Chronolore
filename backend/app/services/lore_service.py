"""
Lore Service: Temporal Graph & Dynamic Chronicle Reconstruction.
Provides time-aware entity profiles, status states, and chronological milestone history
strictly bounded by user progress (timeline_index) with zero future spoilers.
"""

from typing import List, Dict, Optional, Any
from sqlalchemy.orm import Session
from sqlalchemy import and_
from backend.app.models.domain import Entity, EntityFact, Work
from backend.app.models.schemas import EntityProfileOut, TemporalFactOut, EntityListItem
from backend.app.core.timeline import parse_timeline_index


class LoreService:
    @staticmethod
    def get_entity_profile(db: Session, entity_id: str, timeline_index: int) -> Optional[EntityProfileOut]:
        """
        Reconstructs an entity profile and its complete chronological story branch
        strictly up to timeline_index.
        """
        entity = db.query(Entity).filter(Entity.id == entity_id).first()
        if not entity:
            return None

        work = db.query(Work).filter(Work.id == entity.work_id).first()
        work_type = work.type if work else "tv"
        timeline_pos = parse_timeline_index(timeline_index, work_type)

        # Retrieve all facts valid up to timeline_index ordered chronologically
        facts = db.query(EntityFact).filter(
            EntityFact.entity_id == entity_id,
            EntityFact.valid_from_timeline_index <= timeline_index
        ).order_by(EntityFact.valid_from_timeline_index.asc()).all()

        chronicle: List[TemporalFactOut] = []
        attributes: Dict[str, str] = {}
        active_facts: List[EntityFact] = []

        if facts:
            for f in facts:
                # A fact is active at timeline_index if valid_to is None or valid_to > timeline_index
                is_currently_active = (f.valid_to_timeline_index is None) or (f.valid_to_timeline_index > timeline_index)
                
                # Format human readable phase
                from_label = f.source_label or f"TI_{f.valid_from_timeline_index}"
                if f.valid_to_timeline_index and f.valid_to_timeline_index <= timeline_index:
                    to_pos = parse_timeline_index(f.valid_to_timeline_index, work_type)
                    phase = f"Было актуально с {from_label} по {to_pos['label']} (Архив / Устарело)"
                else:
                    phase = f"Актуально с {from_label} по наст. время ({timeline_pos['label']})"

                if is_currently_active:
                    active_facts.append(f)

                chronicle.append(
                    TemporalFactOut(
                        attribute_name=f.attribute_name,
                        attribute_value=f.attribute_value,
                        valid_from=f.valid_from_timeline_index,
                        valid_to=f.valid_to_timeline_index,
                        source_label=f.source_label,
                        is_active=is_currently_active,
                        status_phase=phase
                    )
                )

            earliest_fact = facts[0]
            latest_active = active_facts[-1] if active_facts else facts[-1]

            attributes["Первое появление в сюжете"] = earliest_fact.source_label or "S01E01"
            attributes["Всего глав в биографии"] = f"{len(facts)} глав до {timeline_pos['label']}"
            attributes["Текущий статус действует с"] = latest_active.source_label or timeline_pos["label"]
            current_status = latest_active.attribute_value

            # Построение глав литературной биографии
            biography_chapters = []
            full_bio_paragraphs = []
            for idx, f in enumerate(facts, 1):
                is_active = (f.valid_to_timeline_index is None) or (f.valid_to_timeline_index > timeline_index)
                ch_title = f"Глава {idx}. {f.source_label or ''} — {f.attribute_name}"
                biography_chapters.append({
                    "chapter_number": idx,
                    "title": ch_title,
                    "episode": f.source_label or "S01E01",
                    "text": f.attribute_value,
                    "is_active": is_active,
                    "valid_from": f.valid_from_timeline_index,
                    "valid_to": f.valid_to_timeline_index
                })
                full_bio_paragraphs.append(f"**{ch_title}**\n\n{f.attribute_value}")

            biography = "\n\n".join(full_bio_paragraphs)
        else:
            attributes["Статус в сюжете"] = f"До серии {timeline_pos['label']} объект еще не появлялся в сюжете."
            current_status = f"Объект не представлен до {timeline_pos['label']}."
            biography = f"К моменту серии {timeline_pos['label']} летопись данного объекта еще не началась."
            biography_chapters = []

        return EntityProfileOut(
            id=entity.id,
            work_id=entity.work_id,
            name=entity.name,
            type=entity.type,
            category=entity.category,
            faction=entity.faction,
            avatar_url=entity.avatar_url,
            timeline_position=timeline_pos,
            attributes=attributes,
            current_status=current_status,
            biography=biography,
            biography_chapters=biography_chapters,
            chronicle=chronicle,
            facts_timeline=chronicle
        )

    @staticmethod
    def list_entities_for_work(
        db: Session,
        work_id: str,
        timeline_index: int,
        entity_type: Optional[str] = None,
        category: Optional[str] = None,
        faction: Optional[str] = None,
        min_appearances: int = 1,
        debut_season: Optional[int] = None,
        q: Optional[str] = None
    ) -> List[EntityListItem]:
        """
        Lists all entities known to the story up to timeline_index.
        Supports advanced anti-spoiler filters:
        - entity_type: 'artifact', 'character', 'location', 'beast'
        - category: 'weapons', 'books', 'poisons', 'relics', 'plot_items', etc.
        - faction: 'stark', 'lannister', 'targaryen', 'night_watch', etc.
        - min_appearances: show only entities that appeared >= min_appearances times up to current timeline
        - debut_season: season when the entity first appeared (1..8)
        - q: text search in entity name or current summary
        """
        query = db.query(Entity).filter(Entity.work_id == work_id)
        if entity_type:
            query = query.filter(Entity.type == entity_type)
        if category:
            query = query.filter(Entity.category == category)
        if faction:
            query = query.filter(Entity.faction == faction)

        entities = query.all()
        result = []

        for entity in entities:
            # Query facts valid up to timeline_index
            facts = db.query(EntityFact).filter(
                EntityFact.entity_id == entity.id,
                EntityFact.valid_from_timeline_index <= timeline_index
            ).order_by(EntityFact.valid_from_timeline_index.asc()).all()

            if not facts:
                # Entity has not debuted yet prior to this episode -> Hide it (Anti-Spoiler)
                continue

            # 1. Filter by min_appearances (e.g. > 1 appearance)
            if len(facts) < min_appearances:
                continue

            earliest_fact = facts[0]
            latest_fact = facts[-1]

            # Calculate debut season from timeline index (Season * 10^7)
            entity_debut_season = earliest_fact.valid_from_timeline_index // 10_000_000

            # 2. Filter by debut_season
            if debut_season is not None and entity_debut_season != debut_season:
                continue

            # 3. Filter by text query `q`
            if q:
                q_lower = q.lower().strip()
                match_name = q_lower in entity.name.lower()
                match_id = q_lower in entity.id.lower()
                match_facts = any(q_lower in f.attribute_value.lower() or q_lower in f.attribute_name.lower() for f in facts)
                if not (match_name or match_id or match_facts):
                    continue

            result.append(
                EntityListItem(
                    id=entity.id,
                    name=entity.name,
                    type=entity.type,
                    category=entity.category,
                    faction=entity.faction,
                    avatar_url=entity.avatar_url,
                    current_summary=latest_fact.attribute_value,
                    first_appeared=earliest_fact.source_label,
                    latest_event_label=latest_fact.source_label,
                    appearances_count=len(facts),
                    debut_season=entity_debut_season
                )
            )

        # Sort alphabetically by name
        result.sort(key=lambda x: x.name)
        return result
