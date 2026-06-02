# ROADMAP — Book Swarm System

Build order is deliberate: foundations before the things that depend on
them. Do not start a phase until the previous one's exit criteria are met.
Mark a phase `DONE` only after `blueprint-auditor` passes.

Status legend: `DONE` | `IN PROGRESS` | `TODO`

---

## Phase 0 — Project skeleton  [DONE]

Blueprint: 1.2 (tech stack), 7.1 (environment), repo layout in CLAUDE.md.

- Create the repo layout (core/, agents/, llm/, prompts/, state/, output/,
  config/, tests/, docs/, main.py).
- `pyproject.toml`: Python 3.11+, deps — langgraph, anyio, redis,
  psycopg/sqlalchemy, pydantic, pydantic-settings, python-docx,
  weasyprint, anthropic, celery, pytest, pytest-asyncio, mypy.
- `config/settings.py` with pydantic-settings reading all blueprint 7.2
  env vars. `.env.example` committed.
- `docker-compose.yml` for local Redis 7 + PostgreSQL 15.

Exit: `pip install -e .` works; settings load; `pytest` runs (0 tests ok).

---

## Phase 1 — Data layer  [DONE]

Blueprint: 3.1, 3.2.  Skill: `db-schema`.

- `state/models.py` — `books`, `characters`, `plot_threads`,
  `chapter_drafts` (exact columns/types/CHECKs).
- Migration (Alembic) creating the schema.
- `state/redis_keys.py` — all hot-state keys; `state/redis_client.py`.
- `state/repositories.py` — typed CRUD for every table.
- Tests against a test DB.

Exit: insert/query every table; Redis keys round-trip; `lore_cache` TTL works.

---

## Phase 2 — LLM provider layer  [DONE]

Blueprint: 1.2 (LLM backend note), 7.3 (rate limits).

- `llm/provider.py` — abstract interface; one Anthropic-SDK-shaped impl.
- `llm/client.py` — `asyncio.Semaphore` concurrency cap, exponential
  backoff on 429, JSON-mode helper.
- Separate config slots for worker vs critic API keys (blueprint 7.3).
- Tests with a mocked transport (no live calls).

Exit: a fake call goes through the semaphore + backoff path; JSON helper
parses and validates.

---

## Phase 3 — Core graph + BookState  [DONE]

Blueprint: 5.1, 5.2.  Skill: `langgraph-node`.

- `core/state.py` — `BookState` TypedDict + `ChapterDraft`/`CriticResult`
  Pydantic models.
- `core/graph.py` — the `StateGraph`, 7 nodes, edges, conditional edge.
- `core/nodes.py` — thin node stubs that delegate to agents (agents may be
  stubbed until their phase).

Exit: graph compiles; a dry run with stub agents flows entry->END.

---

## Phase 4 — Tier 1: Orchestrator + Lore Master  [DONE]

Blueprint: 2.1, 4.1.  Skills: `agent-prompt`, `db-schema`.

- `agents/orchestrator.py` + `prompts/orchestrator_architecture.j2` —
  builds the structured outline JSON, splits per-chapter tasks.
- `agents/lore_master.py` — ingests `lore_introduced`, serves
  `character_snapshots` / `open_threads`, detects lore conflicts.

Exit: a book prompt produces a valid outline; Lore Master round-trips
characters/threads and flags a planted conflict.

---

## Phase 5 — Tier 2: Workers + Plot Outline agents  [DONE]

Blueprint: 2.2, 4.2, 4.3.  Skills: `agent-prompt`, `langgraph-node`,
context-isolation rule.

- `agents/plot_outline.py` — scene-by-scene breakdown per chapter.
- `agents/chapter_writer.py` — fiction + non-fiction prompt variants.
- `core/nodes.py::draft_parallel_node` — real `asyncio.gather`, semaphore,
  per-chapter exception handling, skip approved chapters.

Exit: N chapters draft in parallel; CRITICAL — verify a worker's context
contains no other chapter's full text.

---

## Phase 6 — Tier 2: Specialists + Research  [DONE]

Blueprint: 2.2 (specialists), 2.2 (Research Agent).

- `agents/specialists/` — Dialogue Refiner, Sensory Layer, Pacing.
- `agents/research.py` — Anthropic API + web_search, verifies
  `requires_citation: true` claims (non-fiction).
- `core/nodes.py::specialist_node`.

Exit: specialists transform a draft; research returns a citation list.

---

## Phase 7 — Tier 3: Critics + retry loop  [DONE]

Blueprint: 2.3, 4.4, 5.4.  Rule: critic-loop.

- `agents/critics/` — Tone Alignment, Continuity Checker, Fact Checker.
- `core/nodes.py::critique_node` + `route_critique` conditional edge.
- `flag_for_human_review`.

Exit: a failing chapter retries up to 3x then gets flagged; a passing one
proceeds to merge.

---

## Phase 8 — Pyramid merge  [DONE]

Blueprint: 3.3.

- `agents/merge.py` — 500-word summaries, binary-tree pyramid merge.
- `core/nodes.py::pyramid_merge_node`.

Exit: 10+ chapters merge without loading all full texts at once.

---

## Phase 9 — Output layer  [DONE]

Blueprint: 6.1, 6.2, 6.3.

- `output/docx_export.py` (python-docx), `output/pdf_export.py`
  (WeasyPrint).
- `output/cms_publisher.py` — WordPress / Ghost / webhook.
- Human review interface: email summary, diff payload, review endpoint.

Exit: a finished book exports to real `.docx` and PDF.

---

## Phase 10 — Production hardening  [DONE]

Blueprint: 7.3, 7.4.

- Celery + Redis broker job queue.
- Rate-limit semaphore tuned to API tier.
- Sentry error logging / alerting.
- Walk the full blueprint 7.4 checklist end to end.

Exit: every box in blueprint 7.4 is checked.

---

## Per-phase ritual

1. `/implement-phase <n>` (or let it pick the next TODO).
2. Plan mode — confirm file list and blueprint mapping.
3. Implement → tests → `test-runner` → `blueprint-auditor`.
4. Fix until auditor PASS.
5. Mark the phase DONE here. Commit.
