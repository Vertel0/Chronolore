import sys
import os
import json

# Add project root to sys.path
sys.path.insert(0, os.path.abspath("."))

from backend.app.core.db import SessionLocal
from backend.app.services.rag_service import RAGService

db = SessionLocal()

test_cases = [
    {"query": "Кто такой Джон Сноу?", "timeline_index": 10100000, "label": "S01E01"},
    {"query": "Кто такой Джон Сноу?", "timeline_index": 70700000, "label": "S07E07"},
    {"query": "Что произошло на Красной Свадьбе?", "timeline_index": 31000000, "label": "S03E10"}
]

for tc in test_cases:
    print(f"\n=======================================================", flush=True)
    print(f"QUERY: '{tc['query']}' at {tc['label']} (ti={tc['timeline_index']})", flush=True)
    print(f"=======================================================", flush=True)
    res = RAGService.search_and_answer(db, work_id="got", query=tc["query"], timeline_index=tc["timeline_index"], top_k=10)
    print("ANSWER:\n", flush=True)
    print(res.answer.encode('ascii', errors='ignore').decode('ascii'), flush=True)

db.close()
