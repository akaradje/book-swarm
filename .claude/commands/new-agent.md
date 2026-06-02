---
description: Scaffold a new agent (worker / specialist / critic) with prompt, schema, and test
allowed-tools: Read, Grep, Glob, Edit, Write
---

# /new-agent

Create a new agent that conforms to the Book Swarm conventions.

Agent to create: $ARGUMENTS
(Expect: a name and which tier — Tier 2 worker/specialist or Tier 3 critic.)

Steps:
1. Confirm the agent exists in the blueprint (section 2). If it does not,
   STOP and ask — we do not invent agents.
2. Apply the `agent-prompt` skill. Create:
   - `agents/<name>.py` — the agent class, single responsibility.
   - `prompts/.../<name>.j2` — Jinja2 template; fiction+nonfiction
     variants if genre-dependent.
   - A Pydantic model in `agents/schemas.py` for its JSON output.
   - `tests/agents/test_<name>.py` — with a stubbed LLM, no live calls.
3. The agent must:
   - Receive only its whitelisted inputs (workers: see context-isolation
     rule).
   - Emit strict JSON, validated by its Pydantic model.
   - Talk only through `BookState` / repositories.
4. Wire it into the relevant node in `core/nodes.py` if applicable.
5. Run `blueprint-auditor` on the result.
