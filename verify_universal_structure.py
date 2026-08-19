import urllib.request
import json
import time

test_cases = [
    {
        "name": "1. Событие: Красная Свадьба (S03E10)",
        "query": "Что произошло на Красной Свадьбе?",
        "timeline_index": 31000000,
        "label": "S03E10"
    },
    {
        "name": "2. Персонаж с раскрытием происхождения: Джон Сноу (S07E07)",
        "query": "Кто такой Джон Сноу?",
        "timeline_index": 70700000,
        "label": "S07E07"
    },
    {
        "name": "3. Объект лора: Валирийская сталь (S04E01)",
        "query": "Что такое валирийская сталь?",
        "timeline_index": 40100000,
        "label": "S04E01"
    },
    {
        "name": "4. Ранняя серия без спойлеров: Джон Сноу (S01E01)",
        "query": "Кто такой Джон Сноу?",
        "timeline_index": 10100000,
        "label": "S01E01"
    }
]

results = []

for tc in test_cases:
    print(f"\n" + "="*70)
    print(f"ТЕСТ: {tc['name']}")
    print("="*70)
    t0 = time.time()
    req = urllib.request.Request(
        "http://127.0.0.1:8000/api/v1/search",
        data=json.dumps({
            "work_id": "got",
            "query": tc["query"],
            "timeline_index": tc["timeline_index"],
            "top_k": 8
        }).encode("utf-8"),
        headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(req, timeout=90) as res:
            data = json.loads(res.read().decode("utf-8"))
            dur = time.time() - t0
            ans = data.get("answer", "")
            print(f"Ответ получен за {dur:.2f}с:\n")
            print(ans)
            results.append({"test": tc["name"], "duration": dur, "answer": ans})
    except Exception as e:
        print(f"ОШИБКА: {e}")
        results.append({"test": tc["name"], "error": str(e)})

with open("universal_test_results.json", "w", encoding="utf-8") as f:
    json.dump(results, f, ensure_ascii=False, indent=2)

print("\nВсе результаты сохранены в universal_test_results.json")
