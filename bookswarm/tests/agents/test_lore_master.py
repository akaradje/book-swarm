import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from bookswarm.agents.lore_master import LoreMasterAgent
from bookswarm.state import repositories as repo
from bookswarm.state.models import Book


async def _create_book(session: AsyncSession) -> Book:
    return await repo.create_book(session, title="Lore Test", genre="fiction")


@pytest.mark.asyncio
async def test_ingest_lore_creates_character(async_session: AsyncSession):
    book = await _create_book(async_session)
    agent = LoreMasterAgent()

    await agent.ingest_lore(
        async_session,
        book_id=book.id,
        chapter_num=1,
        lore_introduced=[
            {
                "type": "character",
                "name": "Gandalf",
                "description": "A wise wizard",
                "last_known": {"location": "Shire"},
            }
        ],
    )

    chars = await repo.get_characters_by_book(async_session, book.id)
    assert len(chars) == 1
    assert chars[0].name == "Gandalf"
    assert chars[0].introduced_chapter == 1


@pytest.mark.asyncio
async def test_ingest_lore_creates_plot_thread(async_session: AsyncSession):
    book = await _create_book(async_session)
    agent = LoreMasterAgent()

    await agent.ingest_lore(
        async_session,
        book_id=book.id,
        chapter_num=2,
        lore_introduced=[
            {"type": "plot_thread", "description": "Find the ring"}
        ],
    )

    threads = await repo.get_threads_by_book(async_session, book.id)
    assert len(threads) == 1
    assert threads[0].description == "Find the ring"
    assert threads[0].opened_ch == 2


@pytest.mark.asyncio
async def test_ingest_lore_updates_existing_character(async_session: AsyncSession):
    book = await _create_book(async_session)
    agent = LoreMasterAgent()

    # Create character first
    await agent.ingest_lore(
        async_session,
        book_id=book.id,
        chapter_num=1,
        lore_introduced=[
            {"type": "character", "name": "Frodo", "description": "Young hobbit"}
        ],
    )

    # Update same character in later chapter
    await agent.ingest_lore(
        async_session,
        book_id=book.id,
        chapter_num=3,
        lore_introduced=[
            {
                "type": "character",
                "name": "Frodo",
                "description": "Ring-bearer",
                "last_known": {"location": "Rivendell"},
            }
        ],
    )

    chars = await repo.get_characters_by_book(async_session, book.id)
    assert len(chars) == 1  # upsert, not duplicate
    assert chars[0].description == "Ring-bearer"
    assert chars[0].last_known["location"] == "Rivendell"
    assert chars[0].introduced_chapter == 3  # updated


@pytest.mark.asyncio
async def test_get_character_snapshots(async_session: AsyncSession):
    book = await _create_book(async_session)
    agent = LoreMasterAgent()

    await agent.ingest_lore(
        async_session,
        book_id=book.id,
        chapter_num=1,
        lore_introduced=[
            {
                "type": "character",
                "name": "Aragorn",
                "description": "Ranger",
                "last_known": {"location": "Bree"},
            }
        ],
    )

    snapshots = await agent.get_character_snapshots(async_session, book.id)
    assert len(snapshots) == 1
    assert snapshots[0]["name"] == "Aragorn"
    assert snapshots[0]["last_known"]["location"] == "Bree"


@pytest.mark.asyncio
async def test_get_open_threads_filters_correctly(async_session: AsyncSession):
    book = await _create_book(async_session)
    agent = LoreMasterAgent()

    await agent.ingest_lore(
        async_session,
        book_id=book.id,
        chapter_num=1,
        lore_introduced=[
            {"type": "plot_thread", "description": "Open quest"},
            {"type": "plot_thread", "description": "Will be resolved"},
        ],
    )

    # Resolve one thread
    threads = await repo.get_threads_by_book(async_session, book.id)
    await repo.resolve_thread(async_session, threads[1].id, chapter_num=2)

    open_threads = await agent.get_open_threads(async_session, book.id)
    assert len(open_threads) == 1
    assert open_threads[0]["description"] == "Open quest"


@pytest.mark.asyncio
async def test_detect_conflicts_duplicate_name(async_session: AsyncSession):
    book = await _create_book(async_session)
    agent = LoreMasterAgent()

    await agent.ingest_lore(
        async_session,
        book_id=book.id,
        chapter_num=1,
        lore_introduced=[{"type": "character", "name": "Shadow"}],
    )
    await agent.ingest_lore(
        async_session,
        book_id=book.id,
        chapter_num=2,
        lore_introduced=[{"type": "character", "name": "Shadow"}],
    )

    conflicts = await agent.detect_conflicts(async_session, book.id)
    duplicates = [c for c in conflicts if c["type"] == "duplicate_character"]
    assert len(duplicates) >= 1


@pytest.mark.asyncio
async def test_detect_conflicts_stale_thread(async_session: AsyncSession):
    book = await _create_book(async_session)
    agent = LoreMasterAgent()

    # Create a thread in chapter 1 — with staleness threshold at 5,
    # any thread opened before chapter 5 is stale
    await repo.create_plot_thread(
        async_session,
        book_id=book.id,
        description="Ancient quest",
        status="open",
        opened_ch=1,
    )

    conflicts = await agent.detect_conflicts(async_session, book.id)
    stale = [c for c in conflicts if c["type"] == "stale_thread"]
    assert len(stale) >= 1
    assert "Ancient quest" in stale[0]["description"]


@pytest.mark.asyncio
async def test_no_conflicts_on_clean_book(async_session: AsyncSession):
    book = await _create_book(async_session)
    agent = LoreMasterAgent()

    await agent.ingest_lore(
        async_session,
        book_id=book.id,
        chapter_num=3,
        lore_introduced=[{"type": "character", "name": "Unique"}],
    )

    conflicts = await agent.detect_conflicts(async_session, book.id)
    assert conflicts == []
