import sys
import os
import json
import re

# Add project root to sys.path
sys.path.insert(0, os.path.abspath("."))

from backend.app.core.db import SessionLocal
from backend.app.services.rag_service import RAGService

db = SessionLocal()

test_cases = [
    # 1. Jon Snow at S01E01 (should know only Ned Stark's bastard)
    {"query": "Кто такой Джон Сноу?", "timeline_index": 10100000, "label": "S01E01"},
    # 2. Jon Snow at S03E10 (Ned's bastard, Night's Watch, Lord Commander steward, wildlings infiltrator)
    {"query": "Кто такой Джон Сноу?", "timeline_index": 31000000, "label": "S03E10"},
    # 3. Jon Snow at S07E07 (truth revealed: son of Rhaegar Targaryen and Lyanna Stark, Aegon Targaryen)
    {"query": "Кто такой Джон Сноу?", "timeline_index": 70700000, "label": "S07E07"},
    # 4. Non-character event question: Red Wedding at S03E10
    {"query": "Что произошло на Красной Свадьбе?", "timeline_index": 31000000, "label": "S03E10"},
    # 5. Non-character lore question: Valyrian steel at S04E01
    {"query": "Что такое валирийская сталь и мечи?", "timeline_index": 40100000, "label": "S04E01"}
]

print("=== STARTING RAG LOGIC TEST ===")

for tc in test_cases:
    print(f"\n=======================================================")
    print(f"QUERY: '{tc['query']}' at {tc['label']} (ti={tc['timeline_index']})")
    print(f"=======================================================")
    res = RAGService.search_and_answer(db, work_id="got", query=tc["query"], timeline_index=tc["timeline_index"], top_k=10)
    print(f"ANSWER:\n{res.answer}\n")

db.close()
