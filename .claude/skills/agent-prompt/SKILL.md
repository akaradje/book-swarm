---
name: agent-prompt
description: |
  Use this skill when writing, editing, or reviewing any agent prompt
  template, Jinja2 prompt file under prompts/, or the prompt-building code
  in any agent class. Triggers on orchestrator/book-architecture prompts,
  chapter drafting prompts (fiction or non-fiction), critic prompts (tone,
  continuity, fact), research agent prompts, or anything about the JSON
  output contract an agent must emit.
---

# Writing Agent Prompts for Book Swarm

Implements blueprint section 4 (Prompt Templates).

## Core principles

1. **One job per prompt.** A prompt does one thing. No "also check tone"
   bolted onto a drafting prompt.
2. **JSON out, always.** Every prompt ends by demanding a strict JSON
   object. State "OUTPUT JSON ONLY. No prose, no markdown fences."
3. **Validate the JSON.** Every agent parses the response into a Pydantic
   model (`agents/schemas.py`). Reject + retry on validation failure.
4. **Templates, not f-strings.** Prompts are Jinja2 files in `prompts/`,
   split `prompts/fiction/` and `prompts/nonfiction/`. The agent loads the
   right one by `state["genre"]` — this IS the genre-agnostic core.
5. **Immutable style guide.** The style guide block is labelled
   `(immutable)` in the prompt. The model may not reinterpret it.

## Required prompt files (blueprint 4)

```
prompts/orchestrator_architecture.j2     # 4.1 book outline -> JSON
prompts/fiction/chapter_draft.j2         # 4.2
prompts/nonfiction/chapter_draft.j2      # 4.3
prompts/critic_tone.j2                   # 4.4 Tone Alignment
prompts/critic_continuity.j2             # 4.4 Continuity Checker
prompts/nonfiction/critic_fact.j2        # Fact Checker
prompts/merge_summary.j2                 # 500-word chapter summary
```

## Output contracts (must match exactly)

Orchestrator architecture — per chapter:
`chapter_num:int, title:str, core_objective:str, scenes:[{scene_num, description, target_words}], opens_threads:[], closes_threads:[], chapter_hook:str`

Chapter drafting agent:
`chapter_num:int, title:str, word_count:int, content:str, open_threads:[], lore_used:[], lore_introduced:[]`

Critic (tone / continuity):
`pass:bool, score:0-100, issues:[], corrections:[]` (tone)
`pass:bool, conflicts:[{type, description, chapter_ref}]` (continuity)

`lore_introduced` is what the Lore Master ingests after a chapter — get the
field name exactly right or lore tracking silently breaks.

## Fiction vs non-fiction drafting differences

**Fiction (4.2):** Pain-to-Hope arc, sensory detail, natural dialogue,
ends on a hook feeding the next chapter. POV + banned-words enforced.

**Non-fiction (4.3):** Pain-First structure — open with a real failure
story, then sub-sections, close with 3 numbered actionable takeaways.
Every claim needs a reason ("เพราะ..."). One concrete example per
sub-section. Any statistic gets `requires_citation: true`. Cut anything
the reader cannot act on.

## Prompt skeleton

```
SYSTEM: You are <ONE role>. <One-sentence scope. What NOT to do.>
<immutable constraints block>
<world state / inputs — only the whitelisted fields>
TASK: <single concrete task>
OUTPUT JSON ONLY:
{ ...exact schema... }
```

## Checklist

- [ ] Single responsibility — could not be split further.
- [ ] Worker prompts receive only whitelisted context (no full book).
- [ ] Ends with strict JSON-only instruction + exact schema.
- [ ] A matching Pydantic model exists in `agents/schemas.py`.
- [ ] Fiction and non-fiction variants both exist if genre-dependent.
