"""
Unit and Integration Tests for Temporal Lore Graph State Evaluation.
"""

import pytest
from backend.app.services.lore_service import LoreService
from backend.app.core.timeline import tv_to_timeline_index
from backend.app.core.db import SessionLocal


@pytest.fixture(scope="module")
def db_session():
    session = SessionLocal()
    yield session
    session.close()


def test_ned_stark_state_before_and_after_execution(db_session):
    """
    Verifies bi-temporal state reconstruction:
    Ned Stark MUST have 5 chapters at S01E05 (before execution),
    and 9 chapters at S01E09 (where execution occurs).
    """
    s1e5_index = tv_to_timeline_index(1, 5)
    s1e9_index = tv_to_timeline_index(1, 9)

    # 1. Evaluate S01E05
    profile_s1e5 = LoreService.get_entity_profile(db_session, "got_ned_stark", s1e5_index)
    assert profile_s1e5 is not None
    assert len(profile_s1e5.chronicle) == 5
    assert "S01E05" in profile_s1e5.chronicle[-1].source_label
    # Future chapters must NOT exist
    for f in profile_s1e5.chronicle:
        assert f.valid_from <= s1e5_index

    # 2. Evaluate S01E09
    profile_s1e9 = LoreService.get_entity_profile(db_session, "got_ned_stark", s1e9_index)
    assert profile_s1e9 is not None
    assert len(profile_s1e9.chronicle) == 9
    assert "S01E09" in profile_s1e9.chronicle[-1].source_label


def test_jon_snow_state_continuity(db_session):
    """
    Verifies Jon Snow's timeline progression at S01E01 vs S01E05.
    """
    s1e1_index = tv_to_timeline_index(1, 1)
    s1e5_index = tv_to_timeline_index(1, 5)

    p_s1e1 = LoreService.get_entity_profile(db_session, "got_jon_snow", s1e1_index)
    assert p_s1e1 is not None
    assert len(p_s1e1.chronicle) >= 1

    p_s1e5 = LoreService.get_entity_profile(db_session, "got_jon_snow", s1e5_index)
    assert p_s1e5 is not None
    assert len(p_s1e5.chronicle) > len(p_s1e1.chronicle)
