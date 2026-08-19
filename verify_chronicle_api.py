import os
import sys

# Add project root to sys.path
sys.path.insert(0, os.path.abspath("."))

from backend.app.core.db import SessionLocal
from backend.app.services.lore_service import LoreService

db = SessionLocal()

# 1. Categories at S01E01
chars_s01e01 = LoreService.list_entities_for_work(db, 'got', 10100000, 'character')
locs_s01e01 = LoreService.list_entities_for_work(db, 'got', 10100000, 'location')
arts_s01e01 = LoreService.list_entities_for_work(db, 'got', 10100000, 'artifact')

print(f"--- S01E01 База знаний ---")
print(f"Персонажей доступно: {len(chars_s01e01)}")
print(f"Локаций доступно: {len(locs_s01e01)}")
print(f"Артефактов доступно: {len(arts_s01e01)}")

# 2. Jon Snow at S01E01 vs S05E10 vs S06E02 vs S07E07 vs S08E06
for ep_ti, label in [(10100000, "S01E01"), (51000000, "S05E10"), (60200000, "S06E02"), (70700000, "S07E07"), (80600000, "S08E06")]:
    jon = LoreService.get_entity_profile(db, "got_jon_snow", ep_ti)
    print(f"\n[Джон Сноу на момент {label}]:")
    print(f"  Количество вех в летописи к этой серии: {len(jon.chronicle)}")
    print(f"  Актуальный статус: {jon.current_status}")

# 3. Artifact: Sword Ice at S01E01 vs S01E09 vs S04E01
for ep_ti, label in [(10100000, "S01E01"), (10900000, "S01E09"), (40100000, "S04E01")]:
    ice = LoreService.get_entity_profile(db, "got_sword_ice", ep_ti)
    print(f"\n[Меч «Лёд» на момент {label}]:")
    print(f"  Количество вех в летописи к этой серии: {len(ice.chronicle)}")
    print(f"  Актуальное состояние: {ice.current_status}")

db.close()
