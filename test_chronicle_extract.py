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
synopsis_text = "\n".join([c.content for c in s01e01_chunks])

sys_prompt = """Ты — ведущий летописец вселенной «Игра Престолов».
Твоя задача — внимательно прочитать синопсис серии и извлечь ВСЕ важные сюжетные отметки и изменения для:
1. Персонажей (действия, решения, перемещения, смена статуса/титула, тайны, ранения, гибель)
2. Локаций (что произошло в этом замке/городе/регионе, кто прибыл/покинул, осада/битва)
3. Артефактов и Реликвий (появление предметов, мечей из валирийской стали, драконьих яиц/драконов, корон, писем, ядов, смена владельца)

Формат ответа — СТРОГО валидный JSON:
{
  "milestones": [
    {
      "entity_name": "Имя на русском (например: Джон Сноу / Винтерфелл / Меч «Лёд»)",
      "entity_type": "character | location | artifact",
      "attribute_name": "Краткая суть отметки (например: Решение о Дозоре / Казнь дезертира / Прибытие короля)",
      "description": "Подробное, красивое и точное описание события на русском языке (2-4 предложения)."
    }
  ]
}"""

user_prompt = f"Эпизод S01E01:\n{synopsis_text[:3500]}"

payload = {
    "model": "qwen3.7-flash",
    "messages": [
        {"role": "system", "content": sys_prompt},
        {"role": "user", "content": user_prompt}
    ],
    "temperature": 0.1,
    "max_tokens": 3500
}

print("Отправляю запрос в AiTunnel Qwen...")
raw_ans = _call_aitunnel_api(payload, timeout=50)

if raw_ans:
    clean = re.sub(r'<thought>.*?</thought>', '', raw_ans, flags=re.DOTALL).strip()
    match = re.search(r'\{.*\}', clean, re.DOTALL)
    if match:
        data = json.loads(match.group(0))
        print(f"Успешно извлечено {len(data.get('milestones', []))} отметок для S01E01:")
        for m in data.get('milestones', [])[:5]:
            print(f"  [{m['entity_type']}] {m['entity_name']} -> {m['attribute_name']}: {m['description'][:100]}...")
    else:
        print("Ответ не содержит JSON:\n", clean[:300])
else:
    print("Ошибка получения ответа от Qwen.")

db.close()
