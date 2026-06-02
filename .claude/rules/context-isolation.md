# RULE: Context Isolation (highest priority)

This rule overrides convenience. It exists because violating it silently
recreates the exact problem this whole system was built to solve.

## The rule

A **Chapter Drafting Agent** receives, as its entire world knowledge:

| Allowed input          | Source                              |
|------------------------|-------------------------------------|
| scene breakdown        | Plot Outline Agent for that chapter |
| character_snapshots    | Lore Master (`character_snapshots`) |
| open_threads           | Lore Master (`open_threads`)        |
| style_guide            | Redis `book:{id}:style_guide`       |
| prev_chapter_summary   | ≤500 words, from Pyramid/Merge      |

It must **NEVER** receive:

- Full text of any other chapter.
- More than one `prev_chapter_summary`.
- The entire outline (only its own chapter's slice).
- The merged book or any meta-summary.

## Why

If a worker can see the whole book, context windows overflow at scale
(30–100 chapters), latency explodes, and the model's attention degrades —
which is mid-book context rot, the failure mode we exist to prevent.

## Enforcement when writing code

- The function that builds a worker's prompt context takes a **whitelist**
  of fields. If you find yourself passing `state["drafts"]` (all drafts)
  into a worker, stop — that is the bug.
- `prev_chapter_summary` is produced by a Merge/Summary agent, capped at
  500 words. Assert the cap in code.
- Pyramid merge output feeds the Orchestrator's final assembly only. It
  never flows back into `draft_parallel`.

If a task seems to require giving a worker more context, the correct fix
is almost always a better summary or a richer Lore Master snapshot —
not a wider context window.
