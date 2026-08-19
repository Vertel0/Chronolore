"""
Scrapes episode synopses from Game of Thrones Fandom Wiki via MediaWiki API.
Parses wikitext, extracts Synopsis sections, cleans markup, and inserts
timestamped LoreChunks into the ChronoLore database.

Source: https://gameofthrones.fandom.com/api.php
"""

import sys
import os
import re
import json
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import requests
from sqlalchemy.orm import Session
from backend.app.core.db import SessionLocal, init_db
from backend.app.models.domain import LoreChunk
from backend.app.core.timeline import tv_to_timeline_index

# ─────────────────────────────────────────────────────────
# Complete list of 73 Game of Thrones episodes (S01–S08)
# Format: (season, episode, wiki_page_slug)
# ─────────────────────────────────────────────────────────
EPISODES = [
    # Season 1
    (1, 1, "Winter_Is_Coming"),
    (1, 2, "The_Kingsroad"),
    (1, 3, "Lord_Snow"),
    (1, 4, "Cripples,_Bastards,_and_Broken_Things"),
    (1, 5, "The_Wolf_and_the_Lion"),
    (1, 6, "A_Golden_Crown"),
    (1, 7, "You_Win_or_You_Die"),
    (1, 8, "The_Pointy_End"),
    (1, 9, "Baelor"),
    (1, 10, "Fire_and_Blood"),
    # Season 2
    (2, 1, "The_North_Remembers"),
    (2, 2, "The_Night_Lands"),
    (2, 3, "What_Is_Dead_May_Never_Die"),
    (2, 4, "Garden_of_Bones"),
    (2, 5, "The_Ghost_of_Harrenhal"),
    (2, 6, "The_Old_Gods_and_the_New"),
    (2, 7, "A_Man_Without_Honor"),
    (2, 8, "The_Prince_of_Winterfell"),
    (2, 9, "Blackwater"),
    (2, 10, "Valar_Morghulis"),
    # Season 3
    (3, 1, "Valar_Dohaeris"),
    (3, 2, "Dark_Wings,_Dark_Words"),
    (3, 3, "Walk_of_Punishment"),
    (3, 4, "And_Now_His_Watch_Is_Ended"),
    (3, 5, "Kissed_by_Fire"),
    (3, 6, "The_Climb_(episode)"),
    (3, 7, "The_Bear_and_the_Maiden_Fair"),
    (3, 8, "Second_Sons"),
    (3, 9, "The_Rains_of_Castamere_(episode)"),
    (3, 10, "Mhysa"),
    # Season 4
    (4, 1, "Two_Swords_(episode)"),
    (4, 2, "The_Lion_and_the_Rose"),
    (4, 3, "Breaker_of_Chains"),
    (4, 4, "Oathkeeper"),
    (4, 5, "First_of_His_Name"),
    (4, 6, "The_Laws_of_Gods_and_Men"),
    (4, 7, "Mockingbird_(episode)"),
    (4, 8, "The_Mountain_and_the_Viper"),
    (4, 9, "The_Watchers_on_the_Wall"),
    (4, 10, "The_Children"),
    # Season 5
    (5, 1, "The_Wars_to_Come"),
    (5, 2, "The_House_of_Black_and_White_(episode)"),
    (5, 3, "High_Sparrow_(episode)"),
    (5, 4, "Sons_of_the_Harpy"),
    (5, 5, "Kill_the_Boy"),
    (5, 6, "Unbowed,_Unbent,_Unbroken_(episode)"),
    (5, 7, "The_Gift_(episode)"),
    (5, 8, "Hardhome_(episode)"),
    (5, 9, "The_Dance_of_Dragons_(episode)"),
    (5, 10, "Mother's_Mercy"),
    # Season 6
    (6, 1, "The_Red_Woman"),
    (6, 2, "Home_(episode)"),
    (6, 3, "Oathbreaker_(episode)"),
    (6, 4, "Book_of_the_Stranger"),
    (6, 5, "The_Door_(episode)"),
    (6, 6, "Blood_of_My_Blood"),
    (6, 7, "The_Broken_Man"),
    (6, 8, "No_One_(episode)"),
    (6, 9, "Battle_of_the_Bastards"),
    (6, 10, "The_Winds_of_Winter_(episode)"),
    # Season 7
    (7, 1, "Dragonstone_(episode)"),
    (7, 2, "Stormborn"),
    (7, 3, "The_Queen's_Justice"),
    (7, 4, "The_Spoils_of_War"),
    (7, 5, "Eastwatch_(episode)"),
    (7, 6, "Beyond_the_Wall_(episode)"),
    (7, 7, "The_Dragon_and_the_Wolf"),
    # Season 8
    (8, 1, "Winterfell_(episode)"),
    (8, 2, "A_Knight_of_the_Seven_Kingdoms_(Game_of_Thrones)"),
    (8, 3, "The_Long_Night_(Game_of_Thrones)"),
    (8, 4, "The_Last_of_the_Starks"),
    (8, 5, "The_Bells_(Game_of_Thrones)"),
    (8, 6, "The_Iron_Throne_(episode)"),
]

FANDOM_API = "https://gameofthrones.fandom.com/api.php"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}
WIKI_SOURCE_PREFIX = "Wiki"  # e.g. "Wiki S01E01 Synopsis"
CHUNK_SIZE = 1200  # chars per chunk


def fetch_wikitext(page_slug: str) -> str:
    """Fetches raw wikitext for a page from Fandom MediaWiki API with redirects enabled."""
    params = {
        "action": "parse",
        "page": page_slug,
        "prop": "wikitext",
        "redirects": 1,
        "format": "json",
    }
    
    for attempt in range(3):
        try:
            r = requests.get(FANDOM_API, params=params, headers=HEADERS, timeout=12)
            if r.status_code == 200:
                data = r.json()
                if "parse" in data and "wikitext" in data["parse"]:
                    return data["parse"]["wikitext"]["*"]
                elif "error" in data:
                    alt_slug = page_slug.replace("_(episode)", "").replace("(episode)", "").replace("_(Game_of_Thrones)", "").strip()
                    if alt_slug != page_slug:
                        params["page"] = alt_slug
                        r2 = requests.get(FANDOM_API, params=params, headers=HEADERS, timeout=12)
                        if r2.status_code == 200 and "parse" in r2.json():
                            return r2.json()["parse"]["wikitext"]["*"]
        except Exception as e:
            time.sleep(1)
            continue
        time.sleep(0.5)

    return ""


def extract_synopsis(wikitext: str) -> str:
    """Extracts the ==Synopsis== section from wikitext."""
    pattern = r'==\s*Synopsis\s*==\s*\n(.*?)(?=\n==(?!=))'
    match = re.search(pattern, wikitext, re.DOTALL | re.IGNORECASE)
    if match:
        return match.group(1).strip()

    pattern = r'==\s*Recap\s*==\s*\n(.*?)(?=\n==(?!=))'
    match = re.search(pattern, wikitext, re.DOTALL | re.IGNORECASE)
    if match:
        return match.group(1).strip()

    pattern = r'==\s*Plot\s*==\s*\n(.*?)(?=\n==(?!=))'
    match = re.search(pattern, wikitext, re.DOTALL | re.IGNORECASE)
    if match:
        return match.group(1).strip()

    return wikitext


def clean_wikitext(text: str) -> str:
    """Removes wiki markup, HTML tags, references, templates, and formatting."""
    text = re.sub(r'<ref[^>]*>.*?</ref>', '', text, flags=re.DOTALL)
    text = re.sub(r'<ref[^/]*/>', '', text)
    text = re.sub(r'<[^>]+>', '', text)
    text = re.sub(r'\[\[(File|Image):[^\]]*\]\]', '', text, flags=re.IGNORECASE)
    text = re.sub(r'\[\[[^\]]*\|([^\]]*)\]\]', r'\1', text)
    text = re.sub(r'\[\[([^\]]*)\]\]', r'\1', text)
    text = re.sub(r'\{\{[^}]*\}\}', '', text)
    text = re.sub(r'[\{\}\[\]]', '', text)
    text = re.sub(r"'{2,5}", '', text)
    text = re.sub(r'^={2,4}\s*.*?\s*={2,4}\s*$', '', text, flags=re.MULTILINE)
    text = re.sub(r'\n{3,}', '\n\n', text)
    text = re.sub(r'  +', ' ', text)
    return text.strip()


def split_into_chunks(text: str, max_chars: int = CHUNK_SIZE) -> list:
    """Splits text into chunks, breaking at paragraph boundaries."""
    paragraphs = text.split('\n\n')
    chunks = []
    current = ""

    for para in paragraphs:
        para = para.strip()
        if not para:
            continue

        if len(current) + len(para) + 2 <= max_chars:
            current = (current + "\n\n" + para).strip() if current else para
        else:
            if current:
                chunks.append(current)
            if len(para) > max_chars:
                sentences = re.split(r'(?<=[.!?])\s+', para)
                current = ""
                for sent in sentences:
                    if len(current) + len(sent) + 1 <= max_chars:
                        current = (current + " " + sent).strip() if current else sent
                    else:
                        if current:
                            chunks.append(current)
                        current = sent
            else:
                current = para

    if current:
        chunks.append(current)

    return chunks


def scrape_and_ingest():
    """Main function: fetches all 73 episode synopses and inserts into DB."""
    init_db()
    db: Session = SessionLocal()

    deleted = db.query(LoreChunk).filter(
        LoreChunk.source_label.like(f"{WIKI_SOURCE_PREFIX}%")
    ).delete(synchronize_session=False)
    db.commit()
    print(f"Cleared {deleted} existing wiki chunks.")

    total_chunks = 0
    failed_episodes = []

    for season, episode, slug in EPISODES:
        ep_label = f"S{season:02d}E{episode:02d}"
        print(f"[{ep_label}] Fetching: {slug} ...", end=" ", flush=True)

        wikitext = fetch_wikitext(slug)
        if not wikitext:
            print("FAILED (no wikitext)")
            failed_episodes.append(ep_label)
            continue

        synopsis = extract_synopsis(wikitext)
        clean_text = clean_wikitext(synopsis)
        if len(clean_text) < 100:
            print(f"SKIPPED (too short: {len(clean_text)} chars)")
            failed_episodes.append(ep_label)
            continue

        chunks = split_into_chunks(clean_text)
        ti = tv_to_timeline_index(season, episode)

        for i, chunk_text in enumerate(chunks):
            chunk = LoreChunk(
                id=f"wiki_got_s{season:02d}e{episode:02d}_chunk{i+1}",
                work_id="got",
                source_label=f"{WIKI_SOURCE_PREFIX} {ep_label} Synopsis ({i+1}/{len(chunks)})",
                timeline_index=ti,
                content=chunk_text,
                summary=f"Wiki synopsis of {ep_label}, part {i+1} of {len(chunks)}",
            )
            db.merge(chunk)

        db.commit()
        total_chunks += len(chunks)
        print(f"OK ({len(chunks)} chunks, {len(clean_text)} chars)")

        time.sleep(0.15)

    db.close()
    print(f"\n{'='*60}")
    print(f"DONE! Inserted {total_chunks} wiki synopsis chunks for {len(EPISODES) - len(failed_episodes)}/{len(EPISODES)} episodes.")
    if failed_episodes:
        print(f"Failed episodes: {', '.join(failed_episodes)}")
    print(f"{'='*60}")


if __name__ == "__main__":
    scrape_and_ingest()
