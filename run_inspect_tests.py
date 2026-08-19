import sys
import os
import json

# Add project root to sys.path
sys.path.insert(0, os.path.abspath("."))

from backend.app.core.db import SessionLocal
from backend.app.services.rag_service import RAGService

db = SessionLocal()

# Test 1: Jon Snow at S07E07
print("\n" + "="*50, flush=True)
print("TEST 1: Jon Snow at S07E07 (Parentage Reveal & Recency)", flush=True)
print("="*50, flush=True)
res1 = RAGService.search_and_answer(db, work_id="got", query="Кто такой Джон Сноу?", timeline_index=70700000, top_k=10)
with open("test_ans_s07e07.txt", "w", encoding="utf-8") as f:
    f.write(res1.answer)
print("Saved test_ans_s07e07.txt", flush=True)

# Test 2: Red Wedding at S03E10 (Event question - Non-character)
print("\n" + "="*50, flush=True)
print("TEST 2: Red Wedding at S03E10 (Event/Factual question)", flush=True)
print("="*50, flush=True)
res2 = RAGService.search_and_answer(db, work_id="got", query="Что произошло на Красной Свадьбе?", timeline_index=31000000, top_k=10)
with open("test_ans_red_wedding.txt", "w", encoding="utf-8") as f:
    f.write(res2.answer)
print("Saved test_ans_red_wedding.txt", flush=True)

# Test 3: Valyrian Steel (Lore/Object question)
print("\n" + "="*50, flush=True)
print("TEST 3: Valyrian Steel at S04E01 (Lore/Concept question)", flush=True)
print("="*50, flush=True)
res3 = RAGService.search_and_answer(db, work_id="got", query="Что такое валирийская сталь?", timeline_index=40100000, top_k=10)
with open("test_ans_valyrian_steel.txt", "w", encoding="utf-8") as f:
    f.write(res3.answer)
print("Saved test_ans_valyrian_steel.txt", flush=True)

db.close()
