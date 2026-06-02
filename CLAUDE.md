# CLAUDE.md — Book Swarm System

> This file is loaded into **every** Claude Code session in this repo.
> Keep it tight. Detailed/conditional knowledge lives in `.claude/skills/`.
> Three-tier priority: this file < `.claude/rules/*` < explicit user prompt.

## What we are building

A **Multi-Agent Swarm** that produces full-length books (fiction & non-fiction)
with a Word `.docx` + PDF output. The whole point of the architecture is to
avoid three failure modes of single-prompt AI books:

1. **Mid-book context rot** — the model forgets earlier chapters.
2. **Style drift** — tone wanders between chapters.
3. **Lore conflict** — characters / timeline / facts contradict each other.

We solve these with: strict per-agent scope, a central state store, a
critic feedback loop, and pyramid-merge assembly.

## The single source of truth

`docs/BookSwarm_Blueprint.docx` (and its mirror `docs/blueprint.md`) is
**authoritative**. If code and blueprint disagree, the blueprint wins unless
the user explicitly overrides it. Before implementing any component, re-read
the relevant blueprint section. Do not invent components not in the blueprint.

## Architecture in one screen

```
TIER 1  Orchestration   orchestrate -> outline            (+ Lore Master)
TIER 2  Parallel Workers draft_parallel -> specialize      (asyncio.gather)
TIER 3  Critics          critique  -> retry|pass
        Assembly         pyramid_merge -> export
```

LangGraph `StateGraph` drives the flow. `BookState` (a `TypedDict`) is the
shared object. Redis = hot state. PostgreSQL = persistent lore.

## Non-negotiable invariants — DO NOT VIOLATE

- **No agent ever sees the full book.** A drafting worker receives ONLY:
  scene breakdown + character snapshots + style guide + `prev_chapter_summary`
  (≤500 words). Never full prior chapter text.
- **Every agent does exactly one job.** No drafting logic inside a critic,
  no critic logic inside a worker. (Separation of Concerns.)
- **Every worker output passes a critic before merge.** Max 3 retries per
  chapter, then flag for human review — never silently pass.
- **Agents communicate only through state**, never by direct function calls
  to each other. Read/write `BookState` or the Lore Master DB.
- **Pyramid merge is for FINAL ASSEMBLY ONLY.** It is not a way to give a
  worker more context mid-draft.
- **All LLM I/O is JSON.** Agents emit structured JSON, never prose blobs.
  Always validate with a Pydantic model before trusting it.
- **Genre-agnostic core.** Switching fiction/non-fiction changes only prompt
  templates, never `core/` graph code.

## Tech stack (pinned)

- Python 3.11+ — required for asyncio improvements
- LangGraph — orchestration / state machine
- asyncio + anyio — parallel worker execution
- Redis 7.x — hot state  |  PostgreSQL 15+ — persistent lore
- Pydantic v2 — validate every LLM JSON payload
- python-docx + WeasyPrint — `.docx` and PDF export
- Anthropic Python SDK — LLM backend (see note below)
- Celery + Redis broker — production job queue

> **LLM backend note:** the blueprint names `deepseek-v4-pro` /
> `deepseek-v4-flash`. Keep the LLM call behind a provider interface
> (`llm/provider.py`) so the model is one config change. Default code
> targets the Anthropic SDK shape; do not hardcode a vendor anywhere else.

## Repo layout (target)

```
bookswarm/
  core/            LangGraph graph, nodes, BookState  -- genre-agnostic
  agents/          orchestrator, lore_master, workers, specialists, critics
  llm/             provider interface + retry/backoff wrapper
  prompts/         Jinja2 templates, split fiction/ and nonfiction/
  state/           Redis client, PG models, repositories
  output/          docx export, pdf export, cms publisher
  config/          settings (pydantic-settings), env loading
  tests/
  docs/            blueprint.md  (+ original .docx)
  main.py          CLI entry point
```

## How to work in this repo

- **Plan before code.** For any non-trivial task, use plan mode; lay out
  files to touch and the blueprint section being satisfied.
- **One component per change.** Land orchestrator before workers, workers
  before critics. Follow `docs/ROADMAP.md` phase order.
- **Every node/agent ships with a test.** A node without a test is not done.
- **Use the skills.** `langgraph-node`, `agent-prompt`, `db-schema` carry the
  detailed conventions — they load automatically when relevant.
- **Use the subagents.** Delegate blueprint-conformance review to the
  `blueprint-auditor`; delegate test runs to `test-runner`.
- **Never weaken an invariant to make a test pass.** If blocked, stop and ask.

## Coding conventions

- `async def` for anything touching the LLM, Redis, or PG. No blocking calls
  inside the graph.
- Type-hint everything. `mypy` clean.
- No bare `except:` — catch specific exceptions; in `asyncio.gather` use
  `return_exceptions=True` and handle each result.
- Secrets only from env via `config/settings.py`. Never inline a key.
- Keep functions small; a node delegates to agent classes, it is not a
  500-line monolith.

## Definition of done (per component)

1. Matches the blueprint section it implements.
2. Has unit tests; `pytest` green.
3. No invariant above is violated.
4. `blueprint-auditor` subagent review passed.
