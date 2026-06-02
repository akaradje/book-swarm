from typing import Optional, Sequence
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bookswarm.state.models import Book, ChapterDraft, Character, PlotThread


# ── Books ────────────────────────────────────────────────────────────────────

async def create_book(
    session: AsyncSession,
    *,
    title: str,
    genre: str,
    style_guide: Optional[dict] = None,
) -> Book:
    book = Book(title=title, genre=genre, style_guide=style_guide or {})
    session.add(book)
    await session.flush()
    return book


async def get_book(session: AsyncSession, book_id: UUID) -> Optional[Book]:
    return await session.get(Book, book_id)


async def update_book_status(session: AsyncSession, book_id: UUID, status: str) -> None:
    book = await session.get(Book, book_id)
    if book is not None:
        book.status = status
        await session.flush()


# ── Characters ───────────────────────────────────────────────────────────────

async def create_character(
    session: AsyncSession,
    *,
    book_id: UUID,
    name: str,
    description: Optional[str] = None,
    last_known: Optional[dict] = None,
    introduced_chapter: Optional[int] = None,
) -> Character:
    character = Character(
        book_id=book_id,
        name=name,
        description=description,
        last_known=last_known,
        introduced_chapter=introduced_chapter,
    )
    session.add(character)
    await session.flush()
    return character


async def get_characters_by_book(
    session: AsyncSession, book_id: UUID
) -> Sequence[Character]:
    result = await session.execute(
        select(Character).where(Character.book_id == book_id)
    )
    return result.scalars().all()


async def get_character_snapshots(
    session: AsyncSession, book_id: UUID
) -> list[dict]:
    characters = await get_characters_by_book(session, book_id)
    return [
        {
            "id": str(c.id),
            "name": c.name,
            "description": c.description,
            "last_known": c.last_known,
            "introduced_chapter": c.introduced_chapter,
        }
        for c in characters
    ]


async def upsert_character(
    session: AsyncSession,
    *,
    book_id: UUID,
    name: str,
    description: Optional[str] = None,
    last_known: Optional[dict] = None,
    introduced_chapter: Optional[int] = None,
) -> Character:
    result = await session.execute(
        select(Character).where(
            Character.book_id == book_id,
            Character.name == name,
        )
    )
    existing = result.scalars().first()
    if existing is not None:
        if description is not None:
            existing.description = description
        if last_known is not None:
            existing.last_known = last_known
        if introduced_chapter is not None:
            existing.introduced_chapter = introduced_chapter
        await session.flush()
        return existing
    return await create_character(
        session,
        book_id=book_id,
        name=name,
        description=description,
        last_known=last_known,
        introduced_chapter=introduced_chapter,
    )


async def update_character_last_known(
    session: AsyncSession,
    character_id: UUID,
    last_known: dict,
) -> None:
    character = await session.get(Character, character_id)
    if character is not None:
        character.last_known = last_known
        await session.flush()


# ── Plot Threads ─────────────────────────────────────────────────────────────

async def create_plot_thread(
    session: AsyncSession,
    *,
    book_id: UUID,
    description: Optional[str] = None,
    status: str = "open",
    opened_ch: Optional[int] = None,
) -> PlotThread:
    thread = PlotThread(
        book_id=book_id,
        description=description,
        status=status,
        opened_ch=opened_ch,
    )
    session.add(thread)
    await session.flush()
    return thread


async def get_open_threads(
    session: AsyncSession, book_id: UUID
) -> Sequence[PlotThread]:
    result = await session.execute(
        select(PlotThread).where(
            PlotThread.book_id == book_id,
            PlotThread.status == "open",
        )
    )
    return result.scalars().all()


async def get_threads_by_book(
    session: AsyncSession, book_id: UUID
) -> Sequence[PlotThread]:
    result = await session.execute(
        select(PlotThread).where(PlotThread.book_id == book_id)
    )
    return result.scalars().all()


async def resolve_thread(
    session: AsyncSession,
    thread_id: UUID,
    chapter_num: int,
) -> None:
    thread = await session.get(PlotThread, thread_id)
    if thread is not None:
        thread.status = "resolved"
        thread.resolved_ch = chapter_num
        await session.flush()


# ── Chapter Drafts ───────────────────────────────────────────────────────────

async def save_chapter_draft(
    session: AsyncSession,
    *,
    book_id: UUID,
    chapter_num: int,
    content: Optional[str] = None,
    word_count: Optional[int] = None,
    status: str = "draft",
    critic_score: Optional[dict] = None,
) -> ChapterDraft:
    result = await session.execute(
        select(ChapterDraft).where(
            ChapterDraft.book_id == book_id,
            ChapterDraft.chapter_num == chapter_num,
        )
    )
    draft = result.scalars().first()
    if draft is not None:
        if content is not None:
            draft.content = content
        if word_count is not None:
            draft.word_count = word_count
        if critic_score is not None:
            draft.critic_score = critic_score
        draft.status = status
        draft.version = ChapterDraft.version + 1
    else:
        draft = ChapterDraft(
            book_id=book_id,
            chapter_num=chapter_num,
            content=content,
            word_count=word_count,
            status=status,
            critic_score=critic_score,
        )
        session.add(draft)
    await session.flush()
    return draft


async def get_chapter_draft(
    session: AsyncSession,
    book_id: UUID,
    chapter_num: int,
) -> Optional[ChapterDraft]:
    result = await session.execute(
        select(ChapterDraft).where(
            ChapterDraft.book_id == book_id,
            ChapterDraft.chapter_num == chapter_num,
        )
    )
    return result.scalars().first()


async def get_all_drafts(
    session: AsyncSession, book_id: UUID
) -> Sequence[ChapterDraft]:
    result = await session.execute(
        select(ChapterDraft)
        .where(ChapterDraft.book_id == book_id)
        .order_by(ChapterDraft.chapter_num)
    )
    return result.scalars().all()


async def update_draft_status(
    session: AsyncSession,
    book_id: UUID,
    chapter_num: int,
    status: str,
) -> None:
    draft = await get_chapter_draft(session, book_id, chapter_num)
    if draft is not None:
        draft.status = status
        await session.flush()
