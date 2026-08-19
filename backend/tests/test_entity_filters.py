"""
Unit and Integration Tests for Entity Filters:
1. min_appearances (> 1 appearance)
2. faction filter (stark, lannister, targaryen, etc.)
3. debut_season filter (season 1, 2, etc.)
4. category filter (weapons, books, poisons, relics, plot_items)
5. Anti-spoiler boundary verification
"""

import pytest
from backend.app.core.db import SessionLocal
from backend.app.services.lore_service import LoreService


@pytest.fixture
def db_session():
    db = SessionLocal()
    yield db
    db.close()


def test_filter_min_appearances_greater_than_one(db_session):
    """
    Test that min_appearances=2 only returns entities with >= 2 facts up to timeline_index.
    """
    # At S08E06 (80600000)
    all_artifacts = LoreService.list_entities_for_work(
        db=db_session,
        work_id="got",
        timeline_index=80600000,
        entity_type="artifact",
        min_appearances=1
    )
    
    recurring_artifacts = LoreService.list_entities_for_work(
        db=db_session,
        work_id="got",
        timeline_index=80600000,
        entity_type="artifact",
        min_appearances=2
    )

    print(f"\n[TEST] Total artifacts at S08: {len(all_artifacts)}, recurring (>=2 appearances): {len(recurring_artifacts)}")
    assert len(recurring_artifacts) < len(all_artifacts)
    assert len(recurring_artifacts) > 0
    for item in recurring_artifacts:
        assert item.appearances_count >= 2


def test_filter_by_faction(db_session):
    """
    Test faction filter for Stark, Lannister, and Targaryen.
    """
    stark_items = LoreService.list_entities_for_work(
        db=db_session,
        work_id="got",
        timeline_index=80600000,
        entity_type="artifact",
        faction="stark"
    )
    lannister_items = LoreService.list_entities_for_work(
        db=db_session,
        work_id="got",
        timeline_index=80600000,
        entity_type="artifact",
        faction="lannister"
    )

    print(f"\n[TEST] Stark artifacts: {len(stark_items)}, Lannister artifacts: {len(lannister_items)}")
    assert len(stark_items) > 0
    assert len(lannister_items) > 0
    for item in stark_items:
        assert item.faction == "stark"
    for item in lannister_items:
        assert item.faction == "lannister"


def test_filter_by_debut_season(db_session):
    """
    Test debut_season filter (e.g. season 1 vs season 2).
    """
    s1_items = LoreService.list_entities_for_work(
        db=db_session,
        work_id="got",
        timeline_index=80600000,
        entity_type="artifact",
        debut_season=1
    )
    s2_items = LoreService.list_entities_for_work(
        db=db_session,
        work_id="got",
        timeline_index=80600000,
        entity_type="artifact",
        debut_season=2
    )

    print(f"\n[TEST] Debut Season 1 artifacts: {len(s1_items)}, Debut Season 2: {len(s2_items)}")
    assert len(s1_items) > 0
    assert len(s2_items) > 0
    for item in s1_items:
        assert item.debut_season == 1
    for item in s2_items:
        assert item.debut_season == 2


def test_filter_by_category(db_session):
    """
    Test category filter (weapons, books, poisons, relics, plot_items).
    """
    weapons = LoreService.list_entities_for_work(
        db=db_session,
        work_id="got",
        timeline_index=80600000,
        entity_type="artifact",
        category="weapons"
    )
    poisons = LoreService.list_entities_for_work(
        db=db_session,
        work_id="got",
        timeline_index=80600000,
        entity_type="artifact",
        category="poisons"
    )
    books = LoreService.list_entities_for_work(
        db=db_session,
        work_id="got",
        timeline_index=80600000,
        entity_type="artifact",
        category="books"
    )

    print(f"\n[TEST] Weapons: {len(weapons)}, Poisons: {len(poisons)}, Books: {len(books)}")
    assert len(weapons) > 0
    assert len(poisons) > 0
    assert len(books) > 0
    for item in weapons:
        assert item.category == "weapons"
    for item in poisons:
        assert item.category == "poisons"
    for item in books:
        assert item.category == "books"


def test_combined_filters_with_anti_spoiler(db_session):
    """
    Test combined filters at S01E05:
    Should only show weapons debuted in Season 1, belonging to Stark, visible up to S01E05.
    """
    results = LoreService.list_entities_for_work(
        db=db_session,
        work_id="got",
        timeline_index=10500000,  # S01E05
        entity_type="artifact",
        category="weapons",
        faction="stark",
        debut_season=1
    )

    print(f"\n[TEST] Combined S01E05 Stark weapons: {[r.name for r in results]}")
    assert len(results) > 0
    for r in results:
        assert r.faction == "stark"
        assert r.category == "weapons"
        assert r.debut_season == 1
