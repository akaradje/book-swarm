---
name: db-schema
description: |
  Use this skill for any work on the data layer: PostgreSQL tables (books,
  characters, plot_threads, chapter_drafts), SQLAlchemy/Pydantic models in
  state/, Redis hot-state keys, repository functions, the Lore Master DB, or
  migrations. Triggers on state/models.py, state/redis_client.py,
  state/repositories.py, lore conflict detection, or anything about where a
  piece of book data is stored.
---

# Data Layer for Book Swarm

Implements blueprint section 3 (Data Flow & State Management).

## Two stores, two jobs

- **PostgreSQL** = persistent lore. Survives the run. Source of truth for
  characters, plot threads, chapter drafts.
- **Redis** = hot state. Fast, ephemeral, shared between agents mid-run.

Never put persistent lore only in Redis. Never put slow durable writes in
the Redis hot path.

## PostgreSQL tables (blueprint 3.1)

`characters`: id UUID PK, book_id FK->books, name TEXT NOT NULL,
description TEXT, last_known JSONB ({location, emotional_state,
knowledge_state}), introduced_chapter INT, updated_at TIMESTAMP.

`plot_threads`: id UUID PK, book_id FK, description TEXT,
status TEXT CHECK IN ('open','resolved','dropped'),
opened_ch INT, resolved_ch INT.

`chapter_drafts`: chapter_num INT, book_id FK, content TEXT,
word_count INT, status TEXT CHECK IN ('draft','reviewing','approved'),
critic_score JSONB ({tone, continuity, facts}), version INT DEFAULT 1,
PRIMARY KEY (chapter_num, book_id).

A `books` table is implied (every FK references it) — define it: id UUID
PK, title, genre, style_guide JSONB, status, created_at.

Match column names, types, and CHECK constraints exactly. The `status`
enums are referenced across the codebase.

## Redis hot-state keys (blueprint 3.2)

```
book:{book_id}:progress              chapter completion, real-time
book:{book_id}:ch:{n}:draft          raw draft while worker writes
book:{book_id}:lore_cache            latest character snapshots, TTL 1h
book:{book_id}:style_guide           style guide every agent reads
```

Centralize key construction in `state/redis_keys.py` — never scatter
f-string keys through the code. Honor the TTL on `lore_cache`.

## Repository pattern

All DB access goes through `state/repositories.py` functions
(`get_character_snapshots(book_id)`, `upsert_character(...)`,
`get_open_threads(book_id)`, `save_chapter_draft(...)`, ...). Agents and
nodes call repositories, never raw SQL.

## Lore Master responsibilities

- After a worker finishes a chapter, ingest its `lore_introduced` field
  into `characters` / `plot_threads` immediately.
- Serve `character_snapshots` and `open_threads` to a worker BEFORE it
  drafts its chapter.
- Detect conflicts: duplicate character names, timeline contradictions,
  threads never resolved. Surface them to the Continuity Checker.

## Checklist

- [ ] Column names/types/CHECKs match blueprint 3.1 exactly.
- [ ] Redis keys built only via `redis_keys.py`; `lore_cache` TTL set.
- [ ] DB access only through `repositories.py`.
- [ ] Persistent data is in PG, not Redis-only.
- [ ] Tested against a real test DB (or testcontainers), not mocked SQL.
