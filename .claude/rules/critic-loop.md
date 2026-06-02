# RULE: Critic Feedback Loop

Every chapter draft passes Tier 3 critics before it can be merged.

## The flow

```
draft -> [Tone, Continuity, (Fact if non-fiction)] -> route_critique
   route_critique:
     all critics pass            -> "pass"  -> merge
     any critic fails, retry < 3 -> "retry" -> draft_parallel (that chapter)
     any critic fails, retry = 3 -> flag_for_human_review, then "pass"
```

## Hard requirements

- `MAX_RETRY = 3` per chapter. Counter lives in `state["retry_counts"][n]`.
- On retry, the worker receives the critic's `corrections` / `conflicts`
  list as extra prompt input — a blind re-roll is not a retry.
- A chapter must **never** silently bypass critics. After 3 failed retries
  it is flagged for human review (`flag_for_human_review`) and only then
  allowed past — flagged, not hidden.
- Critics are **read-only** w.r.t. content. A critic returns a verdict
  JSON; it does NOT rewrite the chapter. Rewriting is the worker's job.
- The three critics:
  - **Tone Alignment** — chapter vs style guide (tone, sentence length,
    banned words, POV).
  - **Continuity Checker** — chapter vs Lore Master DB (names, timeline,
    open threads addressed). Emits `consistency_score` + `conflict_list`.
  - **Fact Checker** — non-fiction only; re-verifies the Research Agent's
    citations, flags unverifiable claims.

## Critic verdict JSON shape

```json
{ "pass": true, "score": 0-100, "issues": [...], "corrections": [...] }
```

Always validate with a Pydantic model before routing on it.
