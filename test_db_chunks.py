import sqlite3

conn = sqlite3.connect('chronolore.db')
cur = conn.cursor()

cur.execute('SELECT COUNT(*) FROM lore_chunks')
print('Total lore_chunks in DB:', cur.fetchone()[0])

cur.execute("SELECT source_label, timeline_index, SUBSTR(content, 1, 150) FROM lore_chunks WHERE content LIKE '%lyanna%' OR content LIKE '%rhaegar%' OR content LIKE '%лианн%' OR content LIKE '%рейгар%'")
rows = cur.fetchall()
print(f'Total Lyanna/Rhaegar chunks: {len(rows)}')
for row in rows:
    print(f"[{row[0]}] ti={row[1]}: {row[2]}...")

conn.close()
