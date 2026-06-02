# Book Swarm System — Architecture Blueprint v1.0

> Markdown mirror of `BookSwarm_Blueprint.docx`. This is the authoritative
> reference for all development. If anything here is unclear, the `.docx`
> original in this folder governs.

Multi-genre · Dual Output · Production-grade

## 1. System Overview

A Multi-Agent Swarm that produces full books. It fixes three failure modes
of single-prompt AI writing: mid-book context rot, style drift, and
cross-chapter lore conflict. Hundreds of narrowly-scoped bots run in
parallel, coordinated by a LangGraph `StateGraph`, sharing data through a
central Lore Master DB.

### 1.1 Design Principles

- **Separation of Concerns** — each bot does one job, never crosses roles.
- **State-Driven Consistency** — every agent reads/writes central state;
  no agent knows the whole book at once.
- **Feedback Loop First** — every output passes a critic; auto-retry.
- **Pyramid Merge** — merge 2 chapters per round to prevent context overflow.
- **Genre-Agnostic Core** — swap prompt templates to switch fiction /
  non-fiction; never touch core code.

### 1.2 Tech Stack

| Layer | Technology | Why |
|---|---|---|
| Orchestration | LangGraph (Python) | state machine + feedback loop built in |
| Parallel Execution | asyncio + anyio | real concurrent worker agents |
| LLM Backend | deepseek-v4-pro / deepseek-v4-flash | cheap, fast at high volume |
| State Store | Redis + PostgreSQL | Redis = hot state, PG = persistent lore |
| File Export | python-docx + WeasyPrint | Word .docx and print-ready PDF |
| CMS Publish | Webhook (REST) | WordPress / Ghost / Notion |

## 2. 3-Tier Architecture

### 2.1 Tier 1 — Orchestration Layer

Acts as executive editor. Takes user input, decomposes work, builds the
book outline, dispatches tasks to Tier 2.

**Orchestrator Agent** — receives the book prompt (title, genre, word
count, style); calls an Outline sub-agent for a structured JSON table of
contents; splits each chapter outline into a task on the queue; tracks
every worker's progress via LangGraph state; receives finished work from
Tier 3 and triggers the Pyramid Merger.

**Lore Master Agent** — owns the PostgreSQL DB holding characters,
locations, timeline, plot threads; updates the DB from each chapter's
`lore_introduced` field immediately after a worker finishes; supplies
`character_snapshots` and `open_threads` to a worker before it drafts;
auto-detects lore conflicts (duplicate names, timeline clashes).

### 2.2 Tier 2 — Parallel Worker Layer

The heart of the swarm — tens to hundreds of bots run together via asyncio.

**Plot Outline Agents (10–20)** — each takes a chapter topic + book
context; produces a scene-by-scene breakdown as JSON with scene
objectives, characters present, emotional arc, and a chapter hook.

**Chapter Drafting Agents (30–100)** — one agent per chapter, all run
concurrently. Input: scene breakdown + character snapshots + style guide +
prev chapter summary. Output: content JSON with `open_threads` and
`lore_used` / `lore_introduced`.
- Fiction mode: Pain-to-Hope arc, sensory detail, dialogue.
- Non-fiction mode: Pain-First structure, every claim has a reason, ends
  with actionable takeaways.

**Specialist Agents (20)** — Dialogue Refiner (naturalizes dialogue in raw
drafts); Sensory Layer Agent (adds sight/sound/smell/texture to key
scenes); Pacing Agent (checks sentence-length distribution, guards against
over-long paragraphs).

**Research Agent (non-fiction)** — calls the Anthropic API with the
web_search tool; verifies every claim flagged `requires_citation: true`;
returns a citation list merged into the chapter output.

### 2.3 Tier 3 — Critic & Refiner Layer

Every chapter draft passes 3 critic agents before returning to the
Orchestrator. Feedback loop allows sending work back for fixes up to 3
rounds.

**Tone Alignment Agent** — compares chapter to the user's Style Guide;
checks tone, sentence length, banned words, POV consistency; on fail,
returns a diff with correction instructions.

**Continuity Checker Agent** — cross-references the Lore Master DB; checks
character names, timeline coherence, whether open threads are addressed;
produces a `consistency_score` and `conflict_list`.

**Fact Checker Agent (non-fiction)** — re-verifies the Research Agent's
citation list; checks statistical claims' sources still exist and are
current; flags unverifiable claims for the worker to remove or rephrase.

## 3. Data Flow & State Management

### 3.1 Lore Master DB Schema (PostgreSQL)

```sql
CREATE TABLE characters (
  id          UUID PRIMARY KEY,
  book_id     UUID REFERENCES books(id),
  name        TEXT NOT NULL,
  description TEXT,
  last_known  JSONB,   -- { location, emotional_state, knowledge_state }
  introduced_chapter INT,
  updated_at  TIMESTAMP DEFAULT NOW()
);

CREATE TABLE plot_threads (
  id           UUID PRIMARY KEY,
  book_id      UUID REFERENCES books(id),
  description  TEXT,
  status       TEXT CHECK (status IN ('open','resolved','dropped')),
  opened_ch    INT,
  resolved_ch  INT
);

CREATE TABLE chapter_drafts (
  chapter_num  INT,
  book_id      UUID REFERENCES books(id),
  content      TEXT,
  word_count   INT,
  status       TEXT CHECK (status IN ('draft','reviewing','approved')),
  critic_score JSONB,  -- { tone, continuity, facts }
  version      INT DEFAULT 1,
  PRIMARY KEY (chapter_num, book_id)
);
```

(A `books` table is referenced by every FK and must also be defined.)

### 3.2 Redis Hot State

```
book:{book_id}:progress       chapter completion status, real-time
book:{book_id}:ch:{n}:draft   raw draft while a worker is writing
book:{book_id}:lore_cache     latest character snapshots, TTL 1 hour
book:{book_id}:style_guide    style guide every agent must read
```

### 3.3 Pyramid Merge Algorithm

Merge chapter drafts without overflowing the context window:

- Ch1 + Ch2 -> Summary_A (a Merge Agent makes a 500-word summary)
- Ch3 + Ch4 -> Summary_B
- Ch5 + Ch6 -> Summary_C
- Summary_A + Summary_B -> Meta_Summary_AB
- Meta_Summary_AB + Summary_C -> ... continuing as a binary tree
- The Orchestrator uses the meta-summary for final book assembly instead
  of loading every chapter at once.

**Note:** Pyramid Merge is for FINAL ASSEMBLY ONLY. While writing, each
worker gets only `prev_chapter_summary` (500 words), not full text.

## 4. Prompt Templates

### 4.1 Orchestrator — Book Architecture Prompt

```
SYSTEM: You are Executive Editor. Decompose this book into a structured outline.
USER: Book title "{title}", Genre {genre}, Target words {word_count},
      Chapters {num_chapters}, Style {style_description}
For each chapter output JSON:
{ "chapter_num": int, "title": str, "core_objective": str,
  "scenes": [ { "scene_num": int, "description": str, "target_words": int } ],
  "opens_threads": [...], "closes_threads": [...], "chapter_hook": str }
```

### 4.2 Chapter Drafting Agent Prompt (Fiction)

```
SYSTEM: You are Chapter Writer Agent #{agent_id} for book "{title}".
        Write ONLY Chapter {n}. Never summarize other chapters.
STYLE GUIDE (immutable): Tone, POV, Avg sentence, Banned words
WORLD STATE: Characters {character_snapshots}, Open threads {open_threads},
             Prev chapter summary {prev_summary}
TASK: Write Chapter {n} "{chapter_title}", scenes in order {scene_breakdown},
      end with a hook feeding {next_chapter_hook}
OUTPUT JSON ONLY:
{ "chapter_num": int, "title": str, "word_count": int, "content": str,
  "open_threads": [...], "lore_used": [...], "lore_introduced": [...] }
```

### 4.3 Chapter Drafting Agent Prompt (Non-fiction)

```
SYSTEM: You are Chapter Writer Agent #{agent_id} for "{title}".
STRUCTURE: Pain-First writing
  1. Open with a real-world failure story related to {pain_point}
  2. Sub-sections {subsection_list}
  3. Close: 3 actionable numbered takeaways
RULES: every claim needs a reason; 1 concrete example per sub-section;
       flag any statistic as requires_citation: true;
       cut anything the reader cannot act on; target {word_count} ±10%.
```

### 4.4 Critic Agent Prompts

```
Tone Alignment — compare chapter draft to the style guide.
Return JSON: { "pass": bool, "score": 0-100, "issues": [...], "corrections": [...] }

Continuity Checker — check chapter against the lore database.
Return JSON: { "pass": bool,
  "conflicts": [ { "type": str, "description": str, "chapter_ref": int } ] }
```

## 5. LangGraph StateGraph Structure

### 5.1 BookState Schema

```python
from typing import TypedDict, List, Optional

class BookState(TypedDict):
    book_id:        str
    title:          str
    genre:          str          # "fiction" | "nonfiction"
    style_guide:    dict
    outline:        List[dict]    # per-chapter scene breakdowns
    drafts:         dict          # { chapter_num: ChapterDraft }
    lore_state:     dict          # snapshot from Lore Master DB
    critic_results: dict          # { chapter_num: CriticResult }
    retry_counts:   dict          # { chapter_num: int }
    merged_content: Optional[str]
    status:         str           # "outlining"|"drafting"|"reviewing"|"done"
```

### 5.2 Graph Nodes and Edges

```python
from langgraph.graph import StateGraph, END
graph = StateGraph(BookState)

graph.add_node("orchestrate",    orchestrate_node)
graph.add_node("outline",        outline_node)
graph.add_node("draft_parallel", draft_parallel_node)   # asyncio.gather
graph.add_node("specialize",     specialist_node)
graph.add_node("critique",       critique_node)
graph.add_node("merge",          pyramid_merge_node)
graph.add_node("export",         export_node)

graph.set_entry_point("orchestrate")
graph.add_edge("orchestrate",    "outline")
graph.add_edge("outline",        "draft_parallel")
graph.add_edge("draft_parallel", "specialize")
graph.add_edge("specialize",     "critique")
graph.add_conditional_edges("critique", route_critique,
                            { "retry": "draft_parallel", "pass": "merge" })
graph.add_edge("merge",  "export")
graph.add_edge("export", END)
```

### 5.3 Parallel Drafting Node

```python
import asyncio

async def draft_parallel_node(state: BookState) -> BookState:
    tasks = []
    for ch in state["outline"]:
        n = ch["chapter_num"]
        if state["drafts"].get(n, {}).get("status") == "approved":
            continue                                  # skip approved
        tasks.append(draft_chapter(ch, state))
    results = await asyncio.gather(*tasks, return_exceptions=True)
    for result in results:
        if isinstance(result, Exception):
            continue                                  # log + retry that one
        state["drafts"][result["chapter_num"]] = result
    return state
```

### 5.4 Critique Router

```python
def route_critique(state: BookState) -> str:
    MAX_RETRY = 3
    for ch_num, result in state["critic_results"].items():
        if not result["pass"]:
            retries = state["retry_counts"].get(ch_num, 0)
            if retries < MAX_RETRY:
                state["retry_counts"][ch_num] = retries + 1
                return "retry"
            else:
                flag_for_human_review(ch_num, state)
    return "pass"
```

## 6. Output Layer

### 6.1 File Export (Word + PDF)

`export_docx(merged_content, metadata)` — python-docx; per chapter
`add_heading(level=1)` + `add_paragraph(content)`; returns bytes.
`export_pdf(html_content)` — `weasyprint.HTML(string=...).write_pdf()`.

### 6.2 CMS Publisher

`publish_to_cms(content, target)` — branches on target: `wordpress`
(WP REST API), `ghost` (Ghost Admin API), `webhook` (`requests.post`).

### 6.3 Human Review Interface

For each critic-flagged chapter the system sends: an email summary
(chapter counts, pass/fail, issue summary); a web diff viewer
(original vs suggested, per chapter); an approve / request-revision
endpoint `PUT /books/{id}/chapters/{n}/review`.

## 7. Deployment & Infrastructure

### 7.1 Recommended Environment

| Component | Recommended | Note |
|---|---|---|
| Python runtime | 3.11+ | asyncio improvements |
| Redis | 7.x (cloud) | Upstash or Redis Cloud |
| PostgreSQL | 15+ | Supabase or Neon |
| Worker compute | Celery + Redis broker | production job queue |
| Hosting | Railway / Render / AWS ECS | persistent process needed |

### 7.2 Environment Variables

```
ANTHROPIC_API_KEY=sk-ant-...
REDIS_URL=redis://...
DATABASE_URL=postgresql://...
WP_ENDPOINT=https://yoursite.com/wp-json/wp/v2
GHOST_ENDPOINT=https://yoursite.ghost.io/ghost/api/admin
WEBHOOK_URL=https://...
MAX_PARALLEL_WORKERS=50
MAX_RETRY_PER_CHAPTER=3
DEFAULT_CHAPTER_WORDS=3000
```

### 7.3 Rate Limit Management

The Anthropic API has a per-organization rate limit. Manage it with:
`asyncio.Semaphore(n)` to cap concurrent calls; exponential backoff on
429 Too Many Requests; separate API keys for worker vs critic agents so
they do not contend for quota; check console.anthropic.com for the
current tier limit.

### 7.4 Pre-Production Checklist

- Lore Master DB schema created, insert/query tested.
- Style Guide templates ready for both fiction and non-fiction.
- Critics tested on edge cases: too-short chapter, lore conflict, tone drift.
- Pyramid Merge tested with 10+ chapters.
- Export tested for real book-format Word and PDF.
- Rate-limit semaphore tuned to the API key's tier.
- Human review webhook tested end to end.
- Error logging and alerting configured (Sentry recommended).
