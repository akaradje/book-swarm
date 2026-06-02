import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from bookswarm.state import repositories as repo
from bookswarm.state.models import Book


async def _create_book(session: AsyncSession, genre: str = "fiction") -> Book:
    return await repo.create_book(
        session,
        title="Test Book",
        genre=genre,
    )


@pytest.mark.asyncio
async def test_create_and_get_book(async_session: AsyncSession):
    book = await _create_book(async_session)
    fetched = await repo.get_book(async_session, book.id)
    assert fetched is not None
    assert fetched.title == "Test Book"


@pytest.mark.asyncio
async def test_update_book_status(async_session: AsyncSession):
    book = await _create_book(async_session)
    await repo.update_book_status(async_session, book.id, "drafting")
    fetched = await repo.get_book(async_session, book.id)
    assert fetched.status == "drafting"


@pytest.mark.asyncio
async def test_create_character(async_session: AsyncSession):
    book = await _create_book(async_session)
    char = await repo.create_character(
        async_session,
        book_id=book.id,
        name="Alice",
        description="Hero",
    )
    assert char.name == "Alice"


@pytest.mark.asyncio
async def test_get_characters_by_book(async_session: AsyncSession):
    book = await _create_book(async_session)
    await repo.create_character(async_session, book_id=book.id, name="Alice")
    await repo.create_character(async_session, book_id=book.id, name="Bob")
    chars = await repo.get_characters_by_book(async_session, book.id)
    assert len(chars) == 2


@pytest.mark.asyncio
async def test_get_character_snapshots(async_session: AsyncSession):
    book = await _create_book(async_session)
    await repo.create_character(
        async_session,
        book_id=book.id,
        name="Alice",
        description="Hero",
        last_known={"location": "forest"},
    )
    snapshots = await repo.get_character_snapshots(async_session, book.id)
    assert len(snapshots) == 1
    assert snapshots[0]["name"] == "Alice"
    assert snapshots[0]["last_known"]["location"] == "forest"


@pytest.mark.asyncio
async def test_upsert_character_insert(async_session: AsyncSession):
    book = await _create_book(async_session)
    char = await repo.upsert_character(
        async_session,
        book_id=book.id,
        name="Charlie",
    )
    assert char.name == "Charlie"


@pytest.mark.asyncio
async def test_upsert_character_update(async_session: AsyncSession):
    book = await _create_book(async_session)
    await repo.create_character(
        async_session,
        book_id=book.id,
        name="Dana",
        description="Original",
    )
    updated = await repo.upsert_character(
        async_session,
        book_id=book.id,
        name="Dana",
        description="Updated",
    )
    assert updated.description == "Updated"
    chars = await repo.get_characters_by_book(async_session, book.id)
    assert len(chars) == 1


@pytest.mark.asyncio
async def test_update_character_last_known(async_session: AsyncSession):
    book = await _create_book(async_session)
    char = await repo.create_character(async_session, book_id=book.id, name="Eve")
    await repo.update_character_last_known(
        async_session,
        char.id,
        {"location": "city", "emotional_state": "happy"},
    )
    chars = await repo.get_characters_by_book(async_session, book.id)
    assert chars[0].last_known["location"] == "city"


@pytest.mark.asyncio
async def test_create_and_get_plot_threads(async_session: AsyncSession):
    book = await _create_book(async_session)
    await repo.create_plot_thread(
        async_session,
        book_id=book.id,
        description="Thread A",
        opened_ch=1,
    )
    await repo.create_plot_thread(
        async_session,
        book_id=book.id,
        description="Thread B",
        status="resolved",
    )
    open_threads = await repo.get_open_threads(async_session, book.id)
    assert len(open_threads) == 1
    assert open_threads[0].description == "Thread A"


@pytest.mark.asyncio
async def test_resolve_thread(async_session: AsyncSession):
    book = await _create_book(async_session)
    thread = await repo.create_plot_thread(
        async_session, book_id=book.id, description="To resolve"
    )
    await repo.resolve_thread(async_session, thread.id, chapter_num=5)
    all_threads = await repo.get_threads_by_book(async_session, book.id)
    assert all_threads[0].status == "resolved"
    assert all_threads[0].resolved_ch == 5


@pytest.mark.asyncio
async def test_save_and_get_chapter_draft(async_session: AsyncSession):
    book = await _create_book(async_session)
    draft = await repo.save_chapter_draft(
        async_session,
        book_id=book.id,
        chapter_num=1,
        content="Chapter content",
        word_count=1200,
    )
    assert draft.version == 1
    fetched = await repo.get_chapter_draft(async_session, book.id, 1)
    assert fetched is not None
    assert fetched.content == "Chapter content"


@pytest.mark.asyncio
async def test_save_chapter_draft_upsert(async_session: AsyncSession):
    book = await _create_book(async_session)
    await repo.save_chapter_draft(
        async_session,
        book_id=book.id,
        chapter_num=1,
        content="V1",
    )
    draft = await repo.save_chapter_draft(
        async_session,
        book_id=book.id,
        chapter_num=1,
        content="V2",
        status="reviewing",
    )
    assert draft.version == 2
    assert draft.content == "V2"
    all_drafts = await repo.get_all_drafts(async_session, book.id)
    assert len(all_drafts) == 1


@pytest.mark.asyncio
async def test_update_draft_status(async_session: AsyncSession):
    book = await _create_book(async_session)
    await repo.save_chapter_draft(async_session, book_id=book.id, chapter_num=1)
    await repo.update_draft_status(async_session, book.id, 1, "approved")
    draft = await repo.get_chapter_draft(async_session, book.id, 1)
    assert draft.status == "approved"


@pytest.mark.asyncio
async def test_get_all_drafts_ordered(async_session: AsyncSession):
    book = await _create_book(async_session)
    await repo.save_chapter_draft(async_session, book_id=book.id, chapter_num=3)
    await repo.save_chapter_draft(async_session, book_id=book.id, chapter_num=1)
    await repo.save_chapter_draft(async_session, book_id=book.id, chapter_num=2)
    drafts = await repo.get_all_drafts(async_session, book.id)
    assert [d.chapter_num for d in drafts] == [1, 2, 3]
