---
name: langgraph-node
description: |
  Use this skill when creating, editing, or wiring any LangGraph node, edge,
  conditional edge, the BookState schema, or the StateGraph itself. Triggers
  on work in core/graph.py, core/nodes.py, core/state.py, anything mentioning
  StateGraph, add_node, add_edge, add_conditional_edges, draft_parallel,
  route_critique, pyramid merge wiring, or the orchestration flow.
---

# Writing LangGraph Nodes for Book Swarm

Implements blueprint section 5 (LangGraph StateGraph Structure).

## BookState is the contract

`core/state.py` defines `BookState(TypedDict)`. Every node takes a
`BookState` and returns a `BookState`. Fields (blueprint 5.1):

```
book_id, title, genre("fiction"|"nonfiction"), style_guide,
outline (List[dict] per-chapter scene breakdowns),
drafts (dict {chapter_num: ChapterDraft}),
lore_state (snapshot from Lore Master DB),
critic_results (dict {chapter_num: CriticResult}),
retry_counts (dict {chapter_num: int}),
merged_content (Optional[str]),
status ("outlining"|"drafting"|"reviewing"|"done")
```

Do not add fields casually. New state means re-checking every node.

## The seven nodes and their edges (blueprint 5.2)

```
entry -> orchestrate -> outline -> draft_parallel -> specialize -> critique
critique --conditional(route_critique)--> retry: draft_parallel
                                          pass:  merge
merge -> export -> END
```

Node functions live in `core/nodes.py`. Each node is THIN — it loads the
relevant agent class from `agents/` and calls it. No business logic in the
node body itself.

## Node rules

- A node mutates and returns `state`. Never mutate a copy and drop it.
- Async nodes for anything touching LLM/Redis/PG. `draft_parallel` and
  `specialize` are `async def`.
- A node never reaches into another node. Communication is via `state`.
- Update `state["status"]` at the right transitions so progress is
  observable in Redis.

## draft_parallel — the swarm core (blueprint 5.3)

- Build one coroutine per NOT-yet-approved chapter, run them with
  `await asyncio.gather(*tasks, return_exceptions=True)`.
- Skip chapters whose draft status is already `"approved"` (retry path
  re-enters this node — only failed chapters should re-run).
- Each result that `isinstance(result, Exception)` is logged and left for
  individual retry — one chapter failing must not abort the gather.
- Wrap concurrency with `asyncio.Semaphore(MAX_PARALLEL_WORKERS)` so we
  respect the API rate limit (see blueprint 7.3).

## route_critique — the conditional edge (blueprint 5.4)

```python
def route_critique(state: BookState) -> str:
    MAX_RETRY = 3
    for ch_num, result in state["critic_results"].items():
        if not result["pass"]:
            retries = state["retry_counts"].get(ch_num, 0)
            if retries < MAX_RETRY:
                state["retry_counts"][ch_num] = retries + 1
                return "retry"
            flag_for_human_review(ch_num, state)
    return "pass"
```

Returns the string key used in `add_conditional_edges("critique",
route_critique, {"retry": "draft_parallel", "pass": "merge"})`.

## Checklist before saying a node is done

- [ ] Signature is `(state: BookState) -> BookState` (async if needed).
- [ ] Delegates to an agent class, no inline business logic.
- [ ] Does not pass full drafts into a worker (see context-isolation rule).
- [ ] Has a unit test with a fake/stub agent — no live LLM in tests.
- [ ] `status` transition is correct.
