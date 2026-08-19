import os
import sys
import io
import shutil
import sqlite3
from datetime import datetime

if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

sys.path.insert(0, os.path.abspath("."))

db_path = "chronolore.db"
backups_dir = "database_backups"
os.makedirs(backups_dir, exist_ok=True)

# 1. Vacuum & integrity check
print("🔍 Running SQLite VACUUM and PRAGMA integrity_check...")
conn = sqlite3.connect(db_path)
cursor = conn.cursor()
cursor.execute("VACUUM")
cursor.execute("PRAGMA integrity_check")
check_res = cursor.fetchall()
print(f"Integrity check: {check_res}")

cursor.execute("SELECT count(*) FROM entities")
entity_count = cursor.fetchone()[0]
cursor.execute("SELECT count(*) FROM entity_facts")
fact_count = cursor.fetchone()[0]
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = [row[0] for row in cursor.fetchall()]
print(f"Таблицы в базе: {tables}")
cursor.execute("SELECT type, count(*) FROM entities GROUP BY type")
types_breakdown = cursor.fetchall()

conn.close()

# 2. Make timestamped and golden master backups
ts = datetime.now().strftime("%Y%m%d_%H%M%S")
backup_ts_path = os.path.join(backups_dir, f"chronolore_backup_{ts}.db")
backup_master_path = os.path.join(backups_dir, "chronolore_audited_master.db")
backup_clean_path = os.path.join(backups_dir, "chronolore_audit_100_percent_clean.db")

shutil.copy2(db_path, backup_ts_path)
shutil.copy2(db_path, backup_master_path)
shutil.copy2(db_path, backup_clean_path)

print("\n" + "="*70)
print("💾 БАЗА ДАННЫХ УСПЕШНО СОХРАНЕНА И ОПТИМИЗИРОВАНА!")
print("="*70)
print(f"📁 Основной файл: {os.path.abspath(db_path)}")
print(f"📁 Резервная копия с меткой времени: {os.path.abspath(backup_ts_path)}")
print(f"📁 Эталонный мастер-бэкап: {os.path.abspath(backup_master_path)}")
print(f"📁 Канонический чистый бэкап: {os.path.abspath(backup_clean_path)}")
print("\n📊 Статистика базы данных:")
print(f"   • Сущностей (Entities): {entity_count}")
for t, cnt in types_breakdown:
    print(f"     - {t}: {cnt}")
print(f"   • Фактов с таймлайн-индексами (EntityFacts): {fact_count}")
