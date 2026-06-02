import pytest

from bookswarm.agents.specialists import DialogueRefiner, PacingAgent, SensoryLayer
from bookswarm.core.state import ChapterDraft
from bookswarm.llm.client import LLMClient
from bookswarm.llm.schemas import LLMConfig
from bookswarm.tests.llm.test_client import FakeProvider


def make_draft(chapter_num: int = 1) -> ChapterDraft:
    return ChapterDraft(
        chapter_num=chapter_num,
        title="The Test Chapter",
        word_count=500,
        content="The hero entered the cave. 'I don't like this,' said the guide. "
                "'We must proceed,' the hero replied. They walked deeper into "
                "the darkness. The air grew cold and damp. Something skittered "
                "across the stone floor.",
        open_threads=["cave mystery"],
        lore_used=["Hero", "Guide"],
        lore_introduced=[{"type": "location", "name": "Dark Cave"}],
    )


def make_client() -> LLMClient:
    provider = FakeProvider()
    config = LLMConfig(model="test-model", api_key="k")
    return LLMClient(provider, config)


@pytest.mark.asyncio
async def test_dialogue_refiner_returns_modified_draft():
    provider = FakeProvider()
    refined_content = "The hero stepped into the cavern. 'I've got a bad feeling about this,' the guide muttered. 'Trust me,' the hero said, jaw tight. They pressed on. The cold seeped through their cloaks."
    response = ChapterDraft(
        chapter_num=1,
        title="The Test Chapter",
        word_count=450,
        content=refined_content,
        open_threads=["cave mystery"],
        lore_used=["Hero", "Guide"],
        lore_introduced=[],
    )

    async def fake_complete_json(**kwargs):
        return response

    provider.complete_json = fake_complete_json  # type: ignore[method-assign]
    config = LLMConfig(model="test-model", api_key="k")
    client = LLMClient(provider, config)
    agent = DialogueRefiner(client)

    draft = make_draft(1)
    result = await agent.refine(draft, {"tone": "cinematic"})
    assert isinstance(result, ChapterDraft)
    assert result.chapter_num == 1
    assert result.content == refined_content


@pytest.mark.asyncio
async def test_sensory_layer_adds_sensory_detail():
    provider = FakeProvider()
    enriched = "The hero entered the cave, the scent of damp stone filling their nostrils. 'I don't like this,' said the guide, his voice echoing off unseen walls. A cold draft brushed their faces."
    response = ChapterDraft(
        chapter_num=1,
        title="The Test Chapter",
        word_count=520,
        content=enriched,
        open_threads=["cave mystery"],
        lore_used=[],
        lore_introduced=[],
    )

    async def fake_complete_json(**kwargs):
        return response

    provider.complete_json = fake_complete_json  # type: ignore[method-assign]
    config = LLMConfig(model="test-model", api_key="k")
    client = LLMClient(provider, config)
    agent = SensoryLayer(client)

    result = await agent.refine(make_draft(1), {"sensory": "rich"})
    assert isinstance(result, ChapterDraft)
    assert "scent" in result.content or "echoing" in result.content or "cold" in result.content


@pytest.mark.asyncio
async def test_pacing_agent_adjusts_structure():
    provider = FakeProvider()
    adjusted = "The hero entered the cave. 'I don't like this,' the guide said.\n\n'We must proceed,' the hero replied.\n\nThey walked deeper into the darkness. The air grew cold. Damp. Something skittered across the floor."
    response = ChapterDraft(
        chapter_num=1,
        title="The Test Chapter",
        word_count=490,
        content=adjusted,
        open_threads=["cave mystery"],
        lore_used=[],
        lore_introduced=[],
    )

    async def fake_complete_json(**kwargs):
        return response

    provider.complete_json = fake_complete_json  # type: ignore[method-assign]
    config = LLMConfig(model="test-model", api_key="k")
    client = LLMClient(provider, config)
    agent = PacingAgent(client)

    result = await agent.refine(make_draft(1), {"pacing": "fast"})
    assert isinstance(result, ChapterDraft)
    assert result.content == adjusted


@pytest.mark.asyncio
async def test_specialists_preserve_chapter_metadata():
    provider = FakeProvider()
    response = ChapterDraft(
        chapter_num=3,
        title="Original Title",
        word_count=500,
        content="Updated content here.",
        open_threads=["thread_a"],
        lore_used=["Hero"],
        lore_introduced=[{"type": "character", "name": "Villain"}],
    )

    async def fake_complete_json(**kwargs):
        return response

    provider.complete_json = fake_complete_json  # type: ignore[method-assign]
    config = LLMConfig(model="test-model", api_key="k")
    client = LLMClient(provider, config)

    draft = make_draft(3)
    # Run through all three specialists
    for SpecialistClass in [DialogueRefiner, SensoryLayer, PacingAgent]:
        agent = SpecialistClass(client)
        draft = await agent.refine(draft, {})

    assert draft.chapter_num == 3
    assert draft.status == "draft"
