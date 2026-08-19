"""
Main FastAPI Application Entrypoint for ChronoLore.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, RedirectResponse
import os

from backend.app.core.config import settings
from backend.app.core.db import init_db, SessionLocal
from backend.app.api.v1.router import api_v1_router
from seed_data.sample_got import seed_data

app = FastAPI(
    title=settings.PROJECT_NAME,
    version="1.0.0",
    description="Time-Aware Anti-Spoiler Lore Engine & Q&A RAG System"
)

# Enable CORS for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API Router
app.include_router(api_v1_router, prefix=settings.API_V1_STR)

# Ensure DB initialized & seeded on startup
@app.on_event("startup")
def startup_event():
    init_db()
    # Populate seed data if database is empty
    db = SessionLocal()
    from backend.app.models.domain import Work
    if not db.query(Work).first():
        print("Initial database empty, populating seed data...")
        seed_data()
    db.close()


# Mount Static Files for Web Dashboard
static_dir = os.path.join(os.path.dirname(__file__), "static")
os.makedirs(static_dir, exist_ok=True)
app.mount("/static", StaticFiles(directory=static_dir), name="static")


@app.get("/", response_class=HTMLResponse)
@app.get("/map", response_class=HTMLResponse)
def root_main_experience():
    """Serves the ChronoLore 3D War Table & 3 Tomes Interactive Map (Main Experience)."""
    map_path = os.path.join(static_dir, "map.html")
    if os.path.exists(map_path):
        with open(map_path, "r", encoding="utf-8") as f:
            return f.read()
    return "<h1>ChronoLore API is running! Visit /docs for API Swagger.</h1>"

@app.get("/modern")
@app.get("/book")
def redirect_to_main():
    return RedirectResponse(url="/", status_code=301)
