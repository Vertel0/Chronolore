"""
Clean Series Lore Definition for Game of Thrones.
Only registers Work and Entity definitions.
All lore facts and transcript chunks are computed 100% dynamically from real .srt subtitles!
"""

import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from sqlalchemy.orm import Session
from backend.app.core.db import SessionLocal, init_db
from backend.app.models.domain import Work, Entity, EntityFact, LoreChunk
from backend.app.core.timeline import tv_to_timeline_index


def seed_data():
    init_db()
    db: Session = SessionLocal()

    # Clear existing hardcoded tables
    db.query(EntityFact).delete()
    db.query(LoreChunk).delete()
    db.query(Entity).delete()
    db.query(Work).delete()
    db.commit()

    # Work Definition
    got = Work(
        id="got",
        title="Game of Thrones (Complete Series S1-S8)",
        type="tv",
        description="Full 8-season subtitle dialogue database for Game of Thrones.",
        max_timeline_index=tv_to_timeline_index(8, 6)
    )
    db.add(got)
    db.commit()

    # Canonical Characters
    entities = [
        Entity(id="got_ned_stark", work_id="got", name="Eddard 'Ned' Stark", type="character", avatar_url="https://images.unsplash.com/photo-1544005313-94ddf0286df2?w=150"),
        Entity(id="got_jon_snow", work_id="got", name="Jon Snow", type="character", avatar_url="https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=150"),
        Entity(id="got_dany", work_id="got", name="Daenerys Targaryen", type="character", avatar_url="https://images.unsplash.com/photo-1534528741775-53994a69daeb?w=150"),
        Entity(id="got_tyrion", work_id="got", name="Tyrion Lannister", type="character", avatar_url="https://images.unsplash.com/photo-1500648767791-00dcc994a43e?w=150"),
        Entity(id="got_joffrey", work_id="got", name="Joffrey Baratheon", type="character", avatar_url="https://images.unsplash.com/photo-1522075469751-3a6694fb2f61?w=150"),
        Entity(id="got_stannis", work_id="got", name="Stannis Baratheon", type="character", avatar_url=None),
        Entity(id="got_robb", work_id="got", name="Robb Stark", type="character", avatar_url=None),
        Entity(id="got_arya", work_id="got", name="Arya Stark", type="character", avatar_url=None),
        Entity(id="got_sansa", work_id="got", name="Sansa Stark", type="character", avatar_url=None),
        Entity(id="got_bran", work_id="got", name="Bran Stark", type="character", avatar_url=None),
        Entity(id="got_cersei", work_id="got", name="Cersei Lannister", type="character", avatar_url=None),
        Entity(id="got_jaime", work_id="got", name="Jaime Lannister", type="character", avatar_url=None)
    ]
    db.add_all(entities)
    db.commit()
    db.close()
    print("Clean Work & Entity Definitions Registered Successfully!")


if __name__ == "__main__":
    seed_data()
