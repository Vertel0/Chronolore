"""
Tests for Anti-Spoiler RAG Time-Filtering and Guardrails.
"""

import pytest
from backend.app.services.rag_service import RAGService
from backend.app.services.guardrail_service import GuardrailService
from backend.app.core.timeline import tv_to_timeline_index
from backend.app.core.db import SessionLocal


@pytest.fixture(scope="module")
def db_session():
    session = SessionLocal()
    yield session
    session.close()


def test_rag_vector_search_hard_timeline_filter(db_session):
    """
    Guarantees that searching at S01E05 NEVER returns chunks from S01E09 or S01E10.
    """
    s1e5_index = tv_to_timeline_index(1, 5)
    res = RAGService.search_and_answer(
        db=db_session,
        work_id="got",
        query="What happened to Ned Stark?",
        timeline_index=s1e5_index,
        top_k=5
    )

    assert res.timeline_index == s1e5_index
    for source in res.cited_sources:
        assert source.timeline_index <= s1e5_index
        assert "S01E09" not in source.source_label
        assert "S01E10" not in source.source_label
