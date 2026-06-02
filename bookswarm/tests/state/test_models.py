import uuid

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from bookswarm.state.models import Book, ChapterDraft, Character, PlotThread


@pytest.mark.asyncio
async def test_create_book(async_session: AsyncSession):
    book = Book(title="Test Book", genre="fiction")
    async_session.add(book)
    await async_session.flush()

    assert book.id is not None
    assert isinstance(book.id, uuid.UUID)
    assert book.status == "outlining"
    assert book.style_guide == {}


@pytest.mark.asyncio
async def test_book_genre_constraint(async_session: AsyncSession):
    book = Book(title="Bad", genre="poetry")
    async_session.add(book)
    with pytest.raises(IntegrityError):
        await async_session.flush()


@pytest.mark.asyncio
async def test_book_status_constraint(async_session: AsyncSession):
    book = Book(title="Test", genre="nonfiction", status="published")
    async_session.add(book)
    with pytest.raises(IntegrityError):
        await async_session.flush()


@pytest.mark.asyncio
async def test_create_character(async_session: AsyncSession):
    book = Book(title="Book", genre="fiction")
    async_session.add(book)
    await async_session.flush()

    char = Character(
        book_id=book.id,
        name="Alice",
        description="Protagonist",
        last_known={"location": "cafe", "emotional_state": "anxious"},
        introduced_chapter=1,
    )
    async_session.add(char)
    await async_session.flush()

    assert char.id is not None
    assert char.name == "Alice"
    assert char.last_known["location"] == "cafe"


@pytest.mark.asyncio
async def test_character_fk_constraint(async_session: AsyncSession):
    char = Character(book_id=uuid.uuid4(), name="Orphan")
    async_session.add(char)
    with pytest.raises(IntegrityError):
        await async_session.flush()


@pytest.mark.asyncio
async def test_create_plot_thread(async_session: AsyncSession):
    book = Book(title="Book", genre="fiction")
    async_session.add(book)
    await async_session.flush()

    thread = PlotThread(
        book_id=book.id,
        description="Find the artifact",
        status="open",
        opened_ch=2,
    )
    async_session.add(thread)
    await async_session.flush()

    assert thread.status == "open"


@pytest.mark.asyncio
async def test_plot_thread_status_constraint(async_session: AsyncSession):
    book = Book(title="Book", genre="fiction")
    async_session.add(book)
    await async_session.flush()

    thread = PlotThread(book_id=book.id, status="invalid")
    async_session.add(thread)
    with pytest.raises(IntegrityError):
        await async_session.flush()


@pytest.mark.asyncio
async def test_create_chapter_draft(async_session: AsyncSession):
    book = Book(title="Book", genre="fiction")
    async_session.add(book)
    await async_session.flush()

    draft = ChapterDraft(
        chapter_num=1,
        book_id=book.id,
        content="It was a dark and stormy night.",
        word_count=500,
        status="draft",
    )
    async_session.add(draft)
    await async_session.flush()

    assert draft.version == 1
    assert draft.status == "draft"


@pytest.mark.asyncio
async def test_chapter_draft_composite_pk(async_session: AsyncSession):
    book = Book(title="Book", genre="fiction")
    async_session.add(book)
    await async_session.flush()

    draft1 = ChapterDraft(chapter_num=1, book_id=book.id, status="draft")
    async_session.add(draft1)
    await async_session.flush()

    draft2 = ChapterDraft(chapter_num=1, book_id=book.id, status="reviewing")
    async_session.add(draft2)
    with pytest.raises(IntegrityError):
        await async_session.flush()


@pytest.mark.asyncio
async def test_chapter_draft_status_constraint(async_session: AsyncSession):
    book = Book(title="Book", genre="fiction")
    async_session.add(book)
    await async_session.flush()

    draft = ChapterDraft(chapter_num=1, book_id=book.id, status="invalid_status")
    async_session.add(draft)
    with pytest.raises(IntegrityError):
        await async_session.flush()
