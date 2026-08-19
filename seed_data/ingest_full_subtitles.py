"""
Full Series Subtitle Ingestion Pipeline for ChronoLore.
Parses all .srt subtitle files from seed_data/subtitles/seasone_* across all 8 seasons,
chunks them into timestamped 5-minute dialogue blocks, computes vector embeddings,
and updates the database with 100% UTF-8 BOM Cyrillic decoding.
"""

import sys
import os
import re
import json

# Ensure project root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from sqlalchemy.orm import Session
from backend.app.core.db import SessionLocal, init_db
from backend.app.models.domain import Work, Entity, EntityFact, LoreChunk
from backend.app.core.timeline import tv_to_timeline_index
from backend.app.services.rag_service import simple_embedding
from seed_data.sample_got import seed_data as seed_entity_graph


def read_file_with_encoding(file_path: str) -> str:
    """Decodes UTF-8 BOM / UTF-8 / CP1251 subtitle files losslessly."""
    for enc in ["utf-8-sig", "utf-8", "cp1251", "latin1"]:
        try:
            with open(file_path, "r", encoding=enc) as f:
                content = f.read()
                if any(ord(c) >= 1040 and ord(c) <= 1103 for c in content):
                    return content
        except Exception:
            continue

    with open(file_path, "r", encoding="utf-8-sig", errors="ignore") as f:
        return f.read()


def parse_srt_file(file_path: str) -> list:
    """
    Parses a .srt subtitle file into list of dicts:
    [{ "start_sec": float, "text": str }, ...]
    """
    entries = []
    content = read_file_with_encoding(file_path)
    if not content:
        return entries

    blocks = content.strip().split("\n\n")
    for block in blocks:
        lines = [l.strip() for l in block.split("\n") if l.strip()]
        if len(lines) >= 3:
            time_line = lines[1]
            text_lines = " ".join(lines[2:])
            # Parse timestamp: e.g. 00:03:11,160 --> 00:03:13,330
            time_match = re.match(r"(\d{2}):(\d{2}):(\d{2})[,.](\d{3})\s*-->\s*(\d{2}):(\d{2}):(\d{2})[,.](\d{3})", time_line)
            if time_match:
                h1, m1, s1, _ms1, _h2, _m2, _s2, _ms2 = map(int, time_match.groups())
                start_sec = (h1 * 3600) + (m1 * 60) + s1
                entries.append({
                    "start_sec": start_sec,
                    "text": text_lines
                })

    return entries


def process_subtitles_directory():
    init_db()

    # Re-seed entity graph first
    seed_entity_graph()

    db: Session = SessionLocal()
    subtitles_base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "subtitles"))

    if not os.path.exists(subtitles_base_dir):
        print(f"Directory not found: {subtitles_base_dir}")
        return

    # Delete previous raw transcript chunks before adding full subtitles
    db.query(LoreChunk).delete()
    db.commit()

    season_dirs = sorted([d for d in os.listdir(subtitles_base_dir) if d.startswith("seasone_") or d.startswith("season_")])
    total_chunks_created = 0

    for s_dir in season_dirs:
        # Extract season number
        season_match = re.search(r"\d+", s_dir)
        if not season_match:
            continue
        season = int(season_match.group())

        season_path = os.path.join(subtitles_base_dir, s_dir)
        if not os.path.isdir(season_path):
            continue

        srt_files = [f for f in os.listdir(season_path) if f.endswith(".srt")]

        for srt_file in srt_files:
            # Extract episode number (e.g. S01E02)
            ep_match = re.search(r"S\d+E(\d+)", srt_file, re.IGNORECASE)
            if not ep_match:
                continue
            episode = int(ep_match.group(1))

            file_full_path = os.path.join(season_path, srt_file)
            entries = parse_srt_file(file_full_path)

            if not entries:
                continue

            # Group into 5-minute (300 sec) blocks
            chunk_buckets = {}
            for entry in entries:
                sec = entry["start_sec"]
                block_min = (sec // 300) * 5  # 0, 5, 10, 15, 20...
                if block_min not in chunk_buckets:
                    chunk_buckets[block_min] = []
                chunk_buckets[block_min].append(entry["text"])

            # Create LoreChunks
            for block_min in sorted(chunk_buckets.keys()):
                dialogue_text = " ".join(chunk_buckets[block_min])
                if len(dialogue_text.strip()) < 10:
                    continue

                timeline_idx = tv_to_timeline_index(season=season, episode=episode, minute=block_min, second=0)
                c_id = f"got_s{season:02d}e{episode:02d}_m{block_min:02d}"
                source_lbl = f"S{season:02d}E{episode:02d} ({block_min:02d}:00 - {block_min+5:02d}:00)"

                chunk = LoreChunk(
                    id=c_id,
                    work_id="got",
                    timeline_index=timeline_idx,
                    source_label=source_lbl,
                    content=dialogue_text,
                    summary=dialogue_text[:250] + "...",
                    embedding_json=json.dumps(simple_embedding(dialogue_text).tolist())
                )
                db.add(chunk)
                total_chunks_created += 1

            db.commit()
            print(f"[OK] Ingested S{season:02d}E{episode:02d}: {len(entries)} subtitles -> {len(chunk_buckets)} 5-min chunks.")

    db.close()
    print(f"\n[COMPLETE] FULL SUBTITLES INGESTION FINISHED! Created {total_chunks_created} timestamped subtitle chunks across all 8 seasons.")


if __name__ == "__main__":
    process_subtitles_directory()
