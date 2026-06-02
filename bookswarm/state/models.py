import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    PrimaryKeyConstraint,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.ext.asyncio import AsyncAttrs
from sqlalchemy.orm import DeclarativeBase


class Base(AsyncAttrs, DeclarativeBase):
    pass


class Book(Base):
    __tablename__ = "books"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(Text, nullable=False)
    genre = Column(Text, nullable=False)
    style_guide = Column(JSONB, nullable=False, default=dict)
    status = Column(Text, nullable=False, default="outlining")
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    __table_args__ = (
        CheckConstraint(
            "genre IN ('fiction', 'nonfiction')",
            name="ck_books_genre",
        ),
        CheckConstraint(
            "status IN ('outlining', 'drafting', 'reviewing', 'done')",
            name="ck_books_status",
        ),
    )


class Character(Base):
    __tablename__ = "characters"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    book_id = Column(UUID(as_uuid=True), ForeignKey("books.id"), nullable=False)
    name = Column(Text, nullable=False)
    description = Column(Text, nullable=True)
    last_known = Column(JSONB, nullable=True)
    introduced_chapter = Column(Integer, nullable=True)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)


class PlotThread(Base):
    __tablename__ = "plot_threads"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    book_id = Column(UUID(as_uuid=True), ForeignKey("books.id"), nullable=False)
    description = Column(Text, nullable=True)
    status = Column(Text, nullable=False, default="open")
    opened_ch = Column(Integer, nullable=True)
    resolved_ch = Column(Integer, nullable=True)

    __table_args__ = (
        CheckConstraint(
            "status IN ('open', 'resolved', 'dropped')",
            name="ck_plot_threads_status",
        ),
    )


class ChapterDraft(Base):
    __tablename__ = "chapter_drafts"

    chapter_num = Column(Integer, nullable=False)
    book_id = Column(UUID(as_uuid=True), ForeignKey("books.id"), nullable=False)
    content = Column(Text, nullable=True)
    word_count = Column(Integer, nullable=True)
    status = Column(Text, nullable=False, default="draft")
    critic_score = Column(JSONB, nullable=True)
    version = Column(Integer, nullable=False, default=1)

    __table_args__ = (
        PrimaryKeyConstraint("chapter_num", "book_id"),
        CheckConstraint(
            "status IN ('draft', 'reviewing', 'approved')",
            name="ck_chapter_drafts_status",
        ),
    )
