---
description: Implement the next (or named) phase from docs/ROADMAP.md, blueprint-faithfully
allowed-tools: Read, Grep, Glob, Edit, Write, Bash
---

# /implement-phase

Implement a development phase end to end, staying strictly on the blueprint.

Target phase: $ARGUMENTS  (if empty, the first phase not marked DONE)

Steps:
1. Read `docs/ROADMAP.md`; identify the target phase and its exit criteria.
2. Read the blueprint section(s) that phase implements (`docs/blueprint.md`).
3. Enter plan mode. List every file to create/edit and the blueprint
   section each satisfies. Surface any ambiguity for me to resolve BEFORE
   writing code.
4. Implement only that phase's scope — nothing from later phases.
5. Write unit tests for every new node/agent/repository.
6. Run the `test-runner` subagent.
7. Run the `blueprint-auditor` subagent on the changes.
8. If the auditor returns FAIL, fix and re-audit. Do not stop on FAIL.
9. Summarize: files changed, tests added, auditor verdict, and propose
   marking the phase DONE in ROADMAP.md.

Honor every invariant in CLAUDE.md and `.claude/rules/`. If a phase needs
something a later phase provides, stub it with a clear `TODO(phase-N)` and
note it — do not pull future scope forward.
