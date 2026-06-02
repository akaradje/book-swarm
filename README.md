<div align="center">

# 🐝 Book Swarm

**Multi-Agent Swarm for Automated Book Production**

Generate full-length fiction and non-fiction books with a coordinated
swarm of specialized AI agents — from outline to polished `.docx` and PDF.

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg?logo=python&logoColor=white)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![LangGraph](https://img.shields.io/badge/orchestrated%20by-LangGraph-purple.svg)](https://langchain-ai.github.io/langgraph/)
[![Pydantic v2](https://img.shields.io/badge/validation-Pydantic%20v2-yellow.svg)](https://docs.pydantic.dev/)

</div>

---

## Why Book Swarm?

Single-prompt AI books fail in three predictable ways:

| Failure Mode | What Happens | How We Solve It |
|:---|:---|:---|
| **Context Rot** | Model forgets earlier chapters mid-book | Strict per-chapter context isolation — a worker never sees the full book |
| **Style Drift** | Tone wanders between chapters | Centralized style guide + Tone Alignment critic enforces consistency |
| **Lore Conflict** | Characters, timelines, facts contradict | Lore Master DB tracks all entities; Continuity Checker validates every chapter |

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      TIER 1 — Orchestration                 │
│            Orchestrator ─── Lore Master (PostgreSQL)        │
└────────────────────────┬────────────────────────────────────┘
                         │ outline
┌────────────────────────▼────────────────────────────────────┐
│                   TIER 2 — Parallel Workers                 │
│   Plot Outline ─┬─ Chapter Writer ─┬─ Specialists           │
│                 │                  │   ├─ Dialogue Refiner   │
│                 │                  │   ├─ Sensory Layer      │
│                 │                  │   └─ Pacing Agent       │
│                 │                  └─ Research Agent         │
└────────────────────────┬────────────────────────────────────┘
                         │ drafts
┌────────────────────────▼────────────────────────────────────┐
│                     TIER 3 — Critics                        │
│   Tone Alignment ─── Continuity ─── Fact Checker            │
│         │                │               │                  │
│         └────── pass ────┴─────── pass ──┘                  │
│                    │                                        │
│              retry (max 3) ──► flag for human review        │
└────────────────────────┬────────────────────────────────────┘
                         │ approved
┌────────────────────────▼────────────────────────────────────┐
│                     Assembly                                │
│         Pyramid Merge ─── Export (.docx / PDF / CMS)        │
└─────────────────────────────────────────────────────────────┘
```

Coordinated by a **LangGraph `StateGraph`** with Redis for hot state
and PostgreSQL for persistent lore storage.

## Key Features

- **Context Isolation** — Each chapter worker receives only its scene breakdown, character snapshots, style guide, and a ≤500-word summary of the previous chapter. No worker ever sees the full book.
- **Critic Feedback Loop** — Every draft passes through Tone, Continuity, and (for non-fiction) Fact critics. Failed chapters retry with critic corrections — up to 3 attempts before flagging for human review.
- **Pyramid Merge** — Chapters are merged in a binary-tree pattern so no single step loads all full texts at once. Scales to 30–100+ chapters.
- **Genre-Agnostic Core** — Switching between fiction and non-fiction changes only prompt templates, never the graph logic.
- **Structured JSON I/O** — All agent communication uses validated Pydantic models. No prose blobs between agents.
- **Real-Time Web UI** — FastAPI-powered dashboard with Server-Sent Events for live generation progress, chapter status, and critic results.
- **Production Ready** — Celery job queue, Sentry error tracking, configurable rate limiting, and CMS publishing (WordPress, Ghost, webhooks).

## Quick Start

### Prerequisites

- Python 3.11+
- Redis 7.x
- PostgreSQL 15+
- An LLM API key (Anthropic or DeepSeek)

### Installation

```bash
# Clone the repository
git clone https://github.com/akaradje/book-swarm.git
cd book-swarm

# Create a virtual environment
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# Install dependencies
pip install -e ".[web,dev]"

# Copy environment template and configure
cp .env.example .env
# Edit .env with your API keys and database credentials
```

### Start Infrastructure

```bash
# Start Redis and PostgreSQL via Docker
docker compose up -d

# Run database migrations
alembic upgrade head
```

### Launch the Web UI

```bash
# Start the FastAPI server
uvicorn web.app:app --host 0.0.0.0 --port 8000 --reload

# Or use the convenience script (Windows)
start.bat
```

Open [http://localhost:8000](http://localhost:8000) and generate your first book.

### CLI Usage

```bash
bookswarm --title "The Art of War" --genre nonfiction --chapters 12
```

## Project Structure

```
book-swarm/
├── bookswarm/              # Core Python package
│   ├── core/               # LangGraph graph, nodes, BookState
│   ├── agents/             # All agent implementations
│   │   ├── orchestrator.py # Tier 1 — Executive Editor
│   │   ├── lore_master.py  # Tier 1 — Entity & lore tracking
│   │   ├── plot_outline.py # Tier 2 — Scene breakdown
│   │   ├── chapter_writer.py# Tier 2 — Chapter drafting
│   │   ├── specialists/    # Tier 2 — Dialogue, Sensory, Pacing
│   │   ├── research.py     # Tier 2 — Citation verification
│   │   ├── critics/        # Tier 3 — Tone, Continuity, Fact
│   │   └── merge.py        # Pyramid merge assembly
│   ├── llm/                # LLM provider abstraction
│   ├── prompts/            # Jinja2 templates (fiction/ + nonfiction/)
│   ├── state/              # Redis + PostgreSQL models & repos
│   ├── output/             # DOCX, PDF export, CMS publisher
│   ├── config/             # Settings, logging, Sentry
│   └── tests/              # Test suite (pytest-asyncio)
├── web/                    # FastAPI web interface
│   ├── app.py              # API routes + SSE progress stream
│   ├── progress.py         # In-memory progress tracking
│   └── templates/          # HTML templates (Tailwind CSS)
├── alembic/                # Database migrations
├── docs/                   # Blueprint & roadmap
│   ├── blueprint.md        # Authoritative system specification
│   └── ROADMAP.md          # Phased build plan (0–10)
├── .claude/                # Claude Code development harness
│   ├── rules/              # High-priority coding rules
│   ├── skills/             # Auto-loaded conventions
│   ├── agents/             # Code review & test subagents
│   └── commands/           # Custom slash commands
├── pyproject.toml          # Project metadata & dependencies
├── docker-compose.yml      # Local Redis + PostgreSQL
└── start.bat               # Windows quick-start script
```

## Configuration

All configuration is via environment variables. See [`.env.example`](.env.example) for the full list.

| Variable | Description | Default |
|:---|:---|:---|
| `LLM_PROVIDER` | LLM backend (`anthropic` or `deepseek`) | `anthropic` |
| `ANTHROPIC_API_KEY` | Anthropic API key | — |
| `DEEPSEEK_API_KEY` | DeepSeek API key | — |
| `REDIS_URL` | Redis connection string | `redis://localhost:6379/0` |
| `DATABASE_URL` | PostgreSQL connection string | `postgresql+asyncpg://...` |
| `MAX_PARALLEL_WORKERS` | Max concurrent chapter workers | `50` |
| `MAX_RETRY_PER_CHAPTER` | Critic retry limit per chapter | `3` |
| `DEFAULT_CHAPTER_WORDS` | Target words per chapter | `3000` |
| `SENTRY_DSN` | Sentry error tracking DSN | — |
| `LOG_LEVEL` | Logging level | `INFO` |

## Tech Stack

| Layer | Technology |
|:---|:---|
| **Orchestration** | LangGraph StateGraph |
| **Concurrency** | asyncio + anyio |
| **Validation** | Pydantic v2 |
| **LLM Backend** | Anthropic SDK (provider-agnostic) |
| **Hot State** | Redis 7.x |
| **Persistent Storage** | PostgreSQL 15+ (SQLAlchemy + Alembic) |
| **Job Queue** | Celery + Redis broker |
| **Templates** | Jinja2 |
| **Document Export** | python-docx (DOCX) + WeasyPrint (PDF) |
| **Web Framework** | FastAPI + Uvicorn |
| **Frontend** | Tailwind CSS + vanilla JS (SSE) |

## Development

### Running Tests

```bash
# Full test suite
pytest

# With coverage
pytest --cov=bookswarm

# Specific module
pytest bookswarm/tests/agents/test_critics.py -v
```

### Type Checking

```bash
mypy bookswarm/
```

### Development with Claude Code

This project includes a full Claude Code development harness:

```bash
# Open in Claude Code
claude

# Run the orientation prompt (see docs/KICKOFF.md)
# Then implement phases in order:
/implement-phase 0
/implement-phase 1
# ... through phase 10
```

The `.claude/` directory contains skills, rules, and subagents that
enforce architectural invariants during development.

## How It Works

1. **Orchestrator** receives a book prompt and produces a structured outline with chapter breakdowns
2. **Plot Outline** agents create scene-by-scene plans for each chapter
3. **Chapter Writers** draft chapters in parallel, each seeing only its own context
4. **Specialists** refine drafts — improving dialogue, adding sensory detail, adjusting pacing
5. **Critics** evaluate each chapter against the style guide and lore database
6. **Failed chapters** retry with critic feedback (up to 3 times), then flag for human review
7. **Pyramid Merge** assembles approved chapters into a cohesive manuscript
8. **Export** produces `.docx` and PDF outputs, optionally publishing to CMS

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

Please read [`docs/ROADMAP.md`](docs/ROADMAP.md) before starting work — phases must be completed in order.

## License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- Built with [Claude Code](https://claude.ai/code) using a structured multi-agent development workflow
- Orchestrated by [LangGraph](https://langchain-ai.github.io/langgraph/)
- Powered by [Anthropic Claude](https://www.anthropic.com/) and [DeepSeek](https://deepseek.com/)
