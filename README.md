# ⏳ ChronoLore: Time-Aware Anti-Spoiler Lore Engine & Q&A RAG System

**ChronoLore** is an advanced backend system engineered to solve the **"Spoiler Problem"** when searching character lore or asking questions about TV shows, books, and movie universes. 

It guarantees that **no details, character status changes, or plot points occurring after the user's current progress marker (Season/Episode/Chapter)** are ever revealed in search results, character profile states, or AI-generated Q&A answers.

---

## 🚀 Key Backend Architectural Innovations

1. **Bi-Temporal Lore Graph Engine**:
   - Stores entity attributes with explicit time validity bounds: `valid_from_timeline_index` and `valid_to_timeline_index`.
   - Reconstructs character states (e.g. status='Alive' vs status='Deceased') dynamically for any point in time using SQL time-window bounds.

2. **Time-Aware Vector RAG Engine**:
   - Document & subtitle chunks are indexed with monotonic integer `timeline_index` values.
   - Enforces a hard metadata filter at the retrieval layer: `WHERE timeline_index <= user_timeline_index`. Chunks from future episodes are physically excluded from vector search.

3. **Anti-Spoiler Guardrail Middleware**:
   - Secondary validation layer scanning AI-synthesized responses against future facts database to detect and catch accidental leaks or hallucinations before returning data to the client.

4. **Automated AI Ingestion Pipeline**:
   - Subtitle parser (`.srt`/`.vtt`) and raw text chunker.
   - Structured JSON Mode / Pydantic extraction of entities, relationships, and temporal facts from raw transcripts.

---

## 🛠 Project Structure

```
chronolore/
├── backend/
│   ├── app/
│   │   ├── api/v1/          # REST API endpoints (works, entities, search, ingestion)
│   │   ├── core/            # Config, database setup, timeline index calculator
│   │   ├── models/          # SQLAlchemy ORM & Pydantic schemas
│   │   ├── services/        # Lore Service, RAG Engine, Guardrails, Ingestion Pipeline
│   │   ├── static/          # Sleek Web Dashboard (HTML/CSS/JS)
│   │   └── main.py          # FastAPI application
│   └── tests/               # Pytest suite for temporal state & anti-spoiler RAG
├── seed_data/               # Multi-season Game of Thrones temporal dataset
├── requirements.txt
└── run.py                   # One-click server launcher
```

---

## 🧪 Running the Project

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Run Test Suite
```bash
pytest backend/tests -v
```

### 3. Launch Development Server & Dashboard
```bash
python run.py
```
Open **`http://localhost:8000`** in your browser!

---

## 📡 API Endpoints

- `GET /api/v1/works` — Registered universes
- `GET /api/v1/entities/{id}?timeline_index={int}` — Reconstruct entity state at user progress
- `GET /api/v1/entities/work/{work_id}?timeline_index={int}` — List entities with progress-based summaries
- `POST /api/v1/search` — Execute Anti-Spoiler Vector RAG Q&A
- `POST /api/v1/ingest/text` — Ingest text passage with timeline metadata
- `POST /api/v1/ingest/subtitle` — Upload `.srt` subtitle file for automatic chunking & fact extraction
