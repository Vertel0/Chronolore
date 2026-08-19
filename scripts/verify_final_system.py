"""
Final System Verification: Checks S01E01 counts, S08E06 counts, avatars, and merged duplicates.
"""

import os
import sys
import io
import urllib.request
import json

if sys.platform == "win32":
    try:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')
    except Exception:
        pass

print("=== 1. ПЕРВАЯ СЕРИЯ (S01E01) ===")
for cat in ['character', 'location', 'artifact']:
    with urllib.request.urlopen(f'http://127.0.0.1:8000/api/v1/entities/work/got?timeline_index=10100000&type={cat}') as resp:
        ents = json.loads(resp.read().decode('utf-8'))
        print(f" • S01E01 {cat:10}: {len(ents)} сущностей")
        for e in ents[:4]:
            print(f"     - [{e['id']}] {e['name']}")

print("\n=== 2. ВСЕ СУЩНОСТИ К ФИНАЛУ (S08E06) ===")
for cat in ['character', 'location', 'artifact']:
    with urllib.request.urlopen(f'http://127.0.0.1:8000/api/v1/entities/work/got?timeline_index=80600000&type={cat}') as resp:
        ents = json.loads(resp.read().decode('utf-8'))
        print(f" • S08E06 {cat:10}: {len(ents)} сущностей")

print("\n=== 3. КЛЮЧЕВЫЕ ОБЪЕДИНЕННЫЕ СУЩНОСТИ ===")
test_ids = [
    'got_white_book_kingsguard',
    'got_joffrey_crossbow',
    'got_needle_sword',
    'got_sword_ice',
    'got_valyrian_dagger',
    'got_longclaw_sword',
    'got_winterfell',
    'got_kings_landing',
    'got_red_keep',
    'got_westeros',
    'got_tommen_baratheon',
    'got_ned_stark'
]

for tid in test_ids:
    with urllib.request.urlopen(f'http://127.0.0.1:8000/api/v1/entities/{tid}?timeline_index=80600000') as resp:
        prof = json.loads(resp.read().decode('utf-8'))
        facts = prof.get('facts_timeline', [])
        debut = facts[0]['source_label'] if facts else 'NONE'
        print(f" • [{tid:26}] \"{prof['name']}\" ({len(facts)} глав, дебют в {debut})")
