from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from bookswarm.state import repositories as repo


class LoreMasterAgent:
    async def ingest_lore(
        self,
        session: AsyncSession,
        book_id: UUID,
        chapter_num: int,
        lore_introduced: list[dict],
    ) -> None:
        for entry in lore_introduced:
            entry_type = entry.get("type", "")
            if entry_type == "character":
                await repo.upsert_character(
                    session,
                    book_id=book_id,
                    name=entry["name"],
                    description=entry.get("description"),
                    last_known=entry.get("last_known"),
                    introduced_chapter=chapter_num,
                )
            elif entry_type == "plot_thread":
                await repo.create_plot_thread(
                    session,
                    book_id=book_id,
                    description=entry.get("description"),
                    opened_ch=chapter_num,
                )

    async def get_character_snapshots(
        self, session: AsyncSession, book_id: UUID
    ) -> list[dict]:
        return await repo.get_character_snapshots(session, book_id)

    async def get_open_threads(
        self, session: AsyncSession, book_id: UUID
    ) -> list:
        threads = await repo.get_open_threads(session, book_id)
        return [
            {
                "id": str(t.id),
                "description": t.description,
                "opened_ch": t.opened_ch,
            }
            for t in threads
        ]

    async def detect_conflicts(
        self, session: AsyncSession, book_id: UUID
    ) -> list[dict]:
        conflicts: list[dict] = []

        characters = await repo.get_characters_by_book(session, book_id)
        names = [c.name.lower() for c in characters]
        seen: set[str] = set()
        for name in names:
            if name in seen:
                conflicts.append({
                    "type": "duplicate_character",
                    "description": f"Duplicate character name: {name}",
                    "severity": "error",
                })
            seen.add(name)

        threads = await repo.get_threads_by_book(session, book_id)
        for thread in threads:
            if (
                thread.status == "open"
                and thread.opened_ch is not None
                and thread.opened_ch < chapter_num_for_staleness(book_id)
            ):
                conflicts.append({
                    "type": "stale_thread",
                    "description": (
                        f"Thread '{thread.description}' opened chapter "
                        f"{thread.opened_ch} is still open"
                    ),
                    "severity": "warning",
                })

        return conflicts


def chapter_num_for_staleness(book_id: UUID) -> int:
    # Placeholder — in Phase 5+ this will be derived from state["outline"] length.
    # Threads opened > 5 chapters ago are stale.
    return 5
