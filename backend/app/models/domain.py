"""
SQLAlchemy Domain Models for ChronoLore's Temporal Graph & Vector Lore Store.
"""

from typing import Optional
from sqlalchemy import String, Integer, Text, ForeignKey, BigInteger, Float
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Work(Base):
    """Represents a TV show, book series, or movie universe."""
    __tablename__ = "works"

    id: Mapped[str] = mapped_column(String(50), primary_key=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    type: Mapped[str] = mapped_column(String(20), nullable=False)  # "tv", "book", "movie"
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    max_timeline_index: Mapped[int] = mapped_column(BigInteger, default=0)

    entities: Mapped[list["Entity"]] = relationship("Entity", back_populates="work", cascade="all, delete-orphan")
    chunks: Mapped[list["LoreChunk"]] = relationship("LoreChunk", back_populates="work", cascade="all, delete-orphan")


class Entity(Base):
    """Represents a character, location, faction, artifact, or key event."""
    __tablename__ = "entities"

    id: Mapped[str] = mapped_column(String(100), primary_key=True)
    work_id: Mapped[str] = mapped_column(String(50), ForeignKey("works.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    type: Mapped[str] = mapped_column(String(50), nullable=False)  # character, location, faction, artifact, beast
    category: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)  # weapons, books, poisons, relics, plot_items, etc.
    faction: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)  # stark, lannister, targaryen, etc.
    avatar_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    work: Mapped["Work"] = relationship("Work", back_populates="entities")
    facts: Mapped[list["EntityFact"]] = relationship("EntityFact", back_populates="entity", cascade="all, delete-orphan")


class EntityFact(Base):
    """
    Bi-Temporal Fact Table:
    Stores an attribute state (e.g. status='Alive', location='Winterfell') valid between
    [valid_from_timeline_index, valid_to_timeline_index).
    If valid_to_timeline_index is NULL (or 999_999_999_999), the fact is currently active until end of lore.
    """
    __tablename__ = "entity_facts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    entity_id: Mapped[str] = mapped_column(String(100), ForeignKey("entities.id"), nullable=False)
    attribute_name: Mapped[str] = mapped_column(String(100), nullable=False)  # e.g., 'status', 'title', 'location', 'bio'
    attribute_value: Mapped[str] = mapped_column(Text, nullable=False)
    valid_from_timeline_index: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    valid_to_timeline_index: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    source_label: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)  # e.g., 'S01E09'

    entity: Mapped["Entity"] = relationship("Entity", back_populates="facts")


class LoreChunk(Base):
    """
    Timeline-tagged document chunk for Anti-Spoiler RAG.
    Each chunk represents a transcript segment, subtitle block, or book passage.
    """
    __tablename__ = "lore_chunks"

    id: Mapped[str] = mapped_column(String(100), primary_key=True)
    work_id: Mapped[str] = mapped_column(String(50), ForeignKey("works.id"), nullable=False)
    timeline_index: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    source_label: Mapped[str] = mapped_column(String(200), nullable=False)  # e.g. "S01E01 12:30"
    content: Mapped[str] = mapped_column(Text, nullable=False)
    summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    embedding_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON serialized vector array

    work: Mapped["Work"] = relationship("Work", back_populates="chunks")
