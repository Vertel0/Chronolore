"""
API v1 Router Aggregator.
"""

from fastapi import APIRouter
from backend.app.api.v1.works import router as works_router
from backend.app.api.v1.entities import router as entities_router
from backend.app.api.v1.search import router as search_router
from backend.app.api.v1.ingestion import router as ingestion_router

api_v1_router = APIRouter()
api_v1_router.include_router(works_router)
api_v1_router.include_router(entities_router)
api_v1_router.include_router(search_router)
api_v1_router.include_router(ingestion_router)
