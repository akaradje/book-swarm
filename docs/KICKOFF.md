# KICKOFF — Driving this build in Claude Code

This is your operator's manual. It explains the setup files and gives you
the exact prompts to paste into Claude Code, in order.

## What's in `.claude/` and why

| File | Role |
|---|---|
| `CLAUDE.md` | Loaded every session. Architecture + non-negotiable invariants. |
| `.claude/rules/context-isolation.md` | High-priority rule: no worker sees the full book. |
| `.claude/rules/critic-loop.md` | High-priority rule: retry semantics, human-review fallback. |
| `.claude/skills/langgraph-node/` | Auto-loads when touching graph/nodes/state. |
| `.claude/skills/agent-prompt/` | Auto-loads when writing agent prompts/templates. |
| `.claude/skills/db-schema/` | Auto-loads when touching the data layer. |
| `.claude/agents/blueprint-auditor.md` | Subagent: audits code vs blueprint. |
| `.claude/agents/test-runner.md` | Subagent: runs tests, returns tight summary. |
| `.claude/agents/swarm-explorer.md` | Subagent: context-cheap codebase research. |
| `.claude/commands/implement-phase.md` | `/implement-phase` — build a roadmap phase. |
| `.claude/commands/audit.md` | `/audit` — check current changes vs blueprint. |
| `.claude/commands/new-agent.md` | `/new-agent` — scaffold a blueprint agent. |
| `docs/blueprint.md` | The authoritative spec (markdown mirror of the .docx). |
| `docs/ROADMAP.md` | 11 ordered phases, each mapped to blueprint sections. |

**Restart Claude Code after copying these in** — skills and subagents are
discovered at startup.

## Why this design keeps Claude on-topic

- **CLAUDE.md invariants** are repeated as the contract every session, so
  drift gets corrected automatically.
- **Skills** inject detailed conventions *only* when relevant — Claude
  doesn't guess the JSON schema for a critic, it reads it.
- **The `blueprint-auditor` subagent** is a second pair of eyes that maps
  every change back to a blueprint section. Code with no blueprint home is
  flagged as scope creep.
- **The ROADMAP** enforces build order, so Claude never half-builds Tier 3
  before Tier 1 exists.
- **Plan mode** (below) forces a file-list + blueprint-mapping review
  before any code is written.

## Working rhythm — every phase

1. Open Claude Code in the repo root.
2. `/implement-phase` (picks the next TODO phase) or `/implement-phase 3`.
3. Claude enters **plan mode** — review the file list and the
   blueprint-section mapping. Approve or correct it.
4. Claude implements, writes tests, runs `test-runner`, runs
   `blueprint-auditor`.
5. If the auditor says FAIL, let it fix and re-audit.
6. Review the diff yourself. Commit. The phase is marked DONE in ROADMAP.

Tip: start each phase in a **fresh Claude Code session** (`/clear`) so
context stays clean — the swarm-explorer subagent recovers any context
needed without bloating the main window.

---

## The prompts — paste these in order

### Session 0 — orientation (run once)

```
Read CLAUDE.md, docs/blueprint.md, and docs/ROADMAP.md in full.
Then read the three skills in .claude/skills/ and the three subagents in
.claude/agents/. Summarize back to me: the 3-tier architecture, the
non-negotiable invariants, and the phase order. Do not write any code yet.
```

This confirms Claude has absorbed the spec before touching anything.

### Phase 0 — skeleton

```
/implement-phase 0
```
Then, when plan mode shows the file list, check that it includes
`pyproject.toml`, `config/settings.py`, `.env.example`, `docker-compose.yml`,
and the full repo layout from CLAUDE.md — nothing from later phases.

### Phase 1 — data layer

```
/implement-phase 1
```
In plan review, confirm the four tables match `docs/blueprint.md` 3.1
exactly (column names, types, CHECK constraints) and that a `books` table
is included. The `db-schema` skill should auto-load.

### Phase 2 — LLM provider

```
/implement-phase 2
```
Confirm the plan keeps the model behind `llm/provider.py` and includes the
semaphore + exponential-backoff wrapper, plus separate worker/critic key
config (blueprint 7.3).

### Phase 3 — core graph

```
/implement-phase 3
```
Confirm `BookState` matches blueprint 5.1 field-for-field and the 7
nodes / edges / conditional edge match 5.2. The `langgraph-node` skill
should auto-load.

### Phases 4–10

```
/implement-phase 4      (Orchestrator + Lore Master)
/implement-phase 5      (Workers + Plot Outline)
/implement-phase 6      (Specialists + Research)
/implement-phase 7      (Critics + retry loop)
/implement-phase 8      (Pyramid merge)
/implement-phase 9      (Output layer)
/implement-phase 10     (Production hardening)
```

After Phase 5 specifically, run an extra check:

```
/audit
Specifically verify: a Chapter Drafting Agent's prompt context contains
ONLY scene breakdown, character snapshots, style guide, and a single
prev_chapter_summary. Show me the exact function that builds worker
context and confirm state["drafts"] is never passed in whole.
```

### Adding an agent outside the phase flow

```
/new-agent Pacing Agent — Tier 2 specialist
```

### Anytime drift is suspected

```
/audit
```

---

## Guardrails — if Claude starts to wander

Paste this:

```
Stop. Re-read CLAUDE.md and the relevant section of docs/blueprint.md.
State which blueprint section the current work implements. If it does not
map to one, you are off-scope — revert and tell me.
```

And to catch the single most dangerous mistake:

```
Run the blueprint-auditor subagent on the current changes and report its
verdict verbatim before continuing.
```

## A note on the LLM backend

The blueprint names `deepseek-v4-pro` / `deepseek-v4-flash`. The setup
keeps all model calls behind `llm/provider.py`, so the backend is one
config change. If you point it at the Anthropic API instead, verify the
current model strings and rate-limit tiers at the official docs
(`docs.claude.com`) and `console.anthropic.com` — those change over time,
so do not let Claude hardcode a model name from memory.
