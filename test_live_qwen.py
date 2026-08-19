import urllib.request
import json
import time

def query_chronolore(query: str, timeline_index: int, label: str):
    print(f"\n" + "="*60)
    print(f"QUERY: '{query}' at {label} (ti={timeline_index})")
    print("="*60)
    t0 = time.time()
    req = urllib.request.Request(
        "http://127.0.0.1:8000/api/v1/search",
        data=json.dumps({
            "work_id": "got",
            "query": query,
            "timeline_index": timeline_index,
            "top_k": 10
        }).encode("utf-8"),
        headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=90) as res:
        data = json.loads(res.read().decode("utf-8"))
        dur = time.time() - t0
        print(f"Response received in {dur:.2f}s:\n")
        print(data["answer"])

if __name__ == "__main__":
    # Test 1: Non-character event query at S03E10
    query_chronolore("Что произошло на Красной Свадьбе?", 31000000, "S03E10")
    # Test 2: Character query with recency conflict at S07E07
    query_chronolore("Кто такой Джон Сноу?", 70700000, "S07E07")
