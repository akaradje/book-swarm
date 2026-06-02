import pytest

from bookswarm.agents.plot_outline import PlotOutlineAgent
from bookswarm.agents.schemas import ChapterScenePlan, SceneBreakdown
from bookswarm.llm.client import LLMClient, LLMProvider
from bookswarm.llm.schemas import LLMConfig
from bookswarm.tests.llm.test_client import FakeProvider
from pydantic import BaseModel


def make_client() -> LLMClient:
    provider = FakeProvider()
    config = LLMConfig(model="test-model", api_key="k")
    return LLMClient(provider, config)


@pytest.mark.asyncio
async def test_expand_chapter_returns_scene_plan():
    provider = FakeProvider()
    plan = ChapterScenePlan(
        chapter_num=1,
        title="The Cave",
        core_objective="Introduce danger",
        scenes=[
            SceneBreakdown(
                scene_num=1,
                objective="Enter cave",
                characters_present=["Hero"],
                emotional_arc="fear to courage",
                description="Hero steps into darkness.",
                target_words=300,
            )
        ],
        chapter_hook="A growl echoes.",
    )

    async def fake_complete_json(**kwargs):
        return plan

    provider.complete_json = fake_complete_json  # type: ignore[method-assign]
    config = LLMConfig(model="test-model", api_key="k")
    client = LLMClient(provider, config)
    agent = PlotOutlineAgent(client)

    result = await agent.expand_chapter(
        chapter_outline={"chapter_num": 1, "title": "The Cave"},
        book_title="Test Book",
        genre="fiction",
    )
    assert isinstance(result, ChapterScenePlan)
    assert result.chapter_num == 1
    assert len(result.scenes) == 1
    assert result.scenes[0].objective == "Enter cave"


def test_from_settings_creates_agent():
    agent = PlotOutlineAgent.from_settings()
    assert isinstance(agent, PlotOutlineAgent)
