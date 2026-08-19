import os
import sys
import json
import re

# Add project root to sys.path
sys.path.insert(0, os.path.abspath("."))

from backend.app.core.db import SessionLocal
from backend.app.models.domain import LoreChunk
from backend.app.services.rag_service import _call_aitunnel_api

db = SessionLocal()
s01e01_chunks = db.query(LoreChunk).filter(LoreChunk.timeline_index == 10100000, LoreChunk.source_label.like('Wiki%')).all()
synopsis_text = "\n\n".join([c.content for c in s01e01_chunks])

sys_prompt = """Ты — ведущий летописец вселенной «Игра Престолов».
Извлеки все ключевые сюжетные отметки для:
1. Персонажей
2. Локаций
3. Артефактов

Выведи СТРОГО валидный JSON:
{
  "milestones": [
    {
      "entity_name": "Джон Сноу",
      "entity_type": "character",
      "attribute_name": "Решение о Дозоре",
      "description": "Описание на русском."
    }
  ]
}"""

payload = {
    "model": "qwen3.7-flash",
    "messages": [
        {"role": "system", "content": sys_prompt},
        {"role": "user", "content": f"Эпизод S01E01:\n{synopsis_text[:3000]}"}
    ],
    "temperature": 0.05,
    "max_tokens": 3500
}

ans = _call_aitunnel_api(payload, timeout=50)
with open("debug_qwen_raw.txt", "w", encoding="utf-8") as f:
    f.write(ans or "NONE")

print("Raw response saved to debug_qwen_raw.txt. Length:", len(ans) if ans else 0)
db.close()
