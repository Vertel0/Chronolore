import uvicorn
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

if __name__ == "__main__":
    from backend.app.core.db import SessionLocal, init_db
    from backend.app.models.domain import LoreChunk
    
    init_db()
    db = SessionLocal()
    count = db.query(LoreChunk).count()
    db.close()

    if count == 0:
        print("Populating initial 8-season subtitle database...")
        from seed_data.ingest_full_subtitles import process_subtitles_directory
        process_subtitles_directory()
    else:
        print(f"Database ready with {count} timestamped subtitle chunks!")
    
    print("Starting ChronoLore Server at http://127.0.0.1:8000...")
    uvicorn.run("backend.app.main:app", host="127.0.0.1", port=8000, reload=True)
