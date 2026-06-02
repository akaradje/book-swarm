import pytest

from bookswarm.agents.chapter_writer import ChapterWriterAgent, build_worker_context
from bookswarm.agents.schemas import ChapterScenePlan, SceneBreakdown
from bookswarm.core.state import ChapterDraft
from bookswarm.llm.client import LLMClient
from bookswarm.llm.schemas import LLMConfig
from bookswarm.tests.llm.test_client import FakeProvider


def make_plan(chapter_num: int = 1) -> ChapterScenePlan:
    return ChapterScenePlan(
        chapter_num=chapter_num,
        title="The Beginning",
        core_objective="Introduce the world",
        scenes=[
            SceneBreakdown(
                scene_num=1,
                objective="Set the scene",
                characters_present=["Hero"],
                emotional_arc="calm to uneasy",
                description="A quiet village at dawn.",
                target_words=300,
            )
        ],
        chapter_hook="Something stirs in the forest.",
    )


@pytest.mark.asyncio
async def test_draft_chapter_fiction_returns_chapter_draft():
    provider = FakeProvider()
    draft_response = ChapterDraft(
        chapter_num=1,
        title="The Beginning",
        word_count=350,
        content="It was dawn in the village. Something stirred beyond the trees.",
        open_threads=["mystery in forest"],
        lore_used=["Hero"],
        lore_introduced=[{"type": "character", "name": "Hero", "description": "A young farmer"}],
    )

    async def fake_complete_json(**kwargs):
        return draft_response

    provider.complete_json = fake_complete_json  # type: ignore[method-assign]
    config = LLMConfig(model="test-model", api_key="k")
    client = LLMClient(provider, config)
    agent = ChapterWriterAgent(client)

    result = await agent.draft_chapter(
        chapter_plan=make_plan(1),
        character_snapshots=[{"name": "Hero", "description": "A young farmer"}],
        open_threads=[],
        style_guide={"tone": "cinematic", "pov": "third-person"},
        prev_chapter_summary="",
        genre="fiction",
        agent_id=1,
    )
    assert isinstance(result, ChapterDraft)
    assert result.chapter_num == 1
    assert result.status == "draft"
    assert result.content


@pytest.mark.asyncio
async def test_draft_chapter_nonfiction_uses_correct_template():
    provider = FakeProvider()
    captured_template_vars: dict = {}

    async def capture_and_return(**kwargs):
        captured_template_vars["messages"] = kwargs.get("messages", [])
        return ChapterDraft(
            chapter_num=1,
            title="Intro",
            word_count=500,
            content="Non-fiction content here.",
            open_threads=[],
            lore_used=[],
            lore_introduced=[],
        )

    provider.complete_json = capture_and_return  # type: ignore[method-assign]
    config = LLMConfig(model="test-model", api_key="k")
    client = LLMClient(provider, config)
    agent = ChapterWriterAgent(client)

    await agent.draft_chapter(
        chapter_plan=make_plan(1),
        character_snapshots=[],
        open_threads=[],
        style_guide={},
        prev_chapter_summary="",
        genre="nonfiction",
        agent_id=1,
    )

    # Verify the nonfiction template was used (pain-first structure)
    msg = captured_template_vars["messages"][0]["content"]
    assert "Pain-First" in msg or "actionable takeaways" in msg.lower() or "sub-sections" in msg.lower()


@pytest.mark.asyncio
async def test_worker_context_built_correctly():
    """Verify the worker context is built from whitelisted fields only."""
    plan = make_plan(2)
    ctx = build_worker_context(
        chapter_plan=plan,
        character_snapshots=[{"name": "Bob"}],
        open_threads=[{"description": "Quest", "opened_ch": 1}],
        style_guide={"tone": "dark"},
        prev_chapter_summary="Previously on...",
        genre="fiction",
    )
    assert ctx["chapter_num"] == 2
    assert ctx["chapter_plan"] == plan
    assert ctx["character_snapshots"] == [{"name": "Bob"}]
    assert ctx["open_threads"] == [{"description": "Quest", "opened_ch": 1}]
    assert ctx["style_guide"] == {"tone": "dark"}
    assert ctx["genre"] == "fiction"


def test_from_settings_creates_agent():
    agent = ChapterWriterAgent.from_settings()
    assert isinstance(agent, ChapterWriterAgent)
