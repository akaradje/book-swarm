---
description: Audit current uncommitted changes against the blueprint and invariants
allowed-tools: Read, Grep, Glob, Bash
---

# /audit

Check that the current state of the repo conforms to the blueprint.

Steps:
1. Run `git diff --stat` and `git status` to see what changed.
2. Invoke the `blueprint-auditor` subagent on the changed files.
3. Additionally scan for the highest-risk invariant breaks:
   - Any worker prompt/context builder receiving `state["drafts"]` whole,
     the full outline, or more than one `prev_chapter_summary`.
   - Any critic that edits/rewrites chapter content instead of returning
     a verdict.
   - Any chapter path that can skip critics or exceed MAX_RETRY without a
     human-review flag.
   - Any direct agent-to-agent call bypassing `BookState`.
   - Genre-specific logic leaking into `core/`.
   - LLM responses consumed without Pydantic validation.
4. Report a consolidated verdict with file:line references. Do not fix —
   just report, so I can decide.
