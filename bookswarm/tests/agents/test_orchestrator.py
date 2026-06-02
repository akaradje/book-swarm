import pytest
from jinja2 import Environment, FileSystemLoader

from bookswarm.agents.orchestrator import (
    ORCHESTRATOR_SYSTEM_PROMPT,
    OrchestratorAgent,
)
from bookswarm.agents.schemas import BookOutline, ChapterOutline, Scene
from bookswarm.llm.client import LLMClient
from bookswarm.llm.schemas import LLMConfig
from bookswarm.tests.llm.test_client import FakeProvider


def make_client() -> LLMClient:
    provider = FakeProvider()
    config = LLMConfig(model="test-model", api_key="k")
    return LLMClient(provider, config)


@pytest.mark.asyncio
async def test_build_outline_returns_book_outline():
    provider = FakeProvider()
    provider.set_response(
        '{"name": "test", "value": 42}'  # wrong schema but valid JSON
    )
    config = LLMConfig(model="test-model", api_key="k")
    client = LLMClient(provider, config)
    agent = OrchestratorAgent(client)

    # Make complete_json return a valid BookOutline by patching the provider
    from bookswarm.agents.schemas import BookOutline

    async def fake_complete_json(**kwargs):
        return BookOutline(
            chapters=[
                ChapterOutline(
                    chapter_num=1,
                    title="The Beginning",
                    core_objective="Introduce hero",
                    scenes=[
                        Scene(
                            scene_num=1,
                            description="Opening scene",
                            target_words=500,
                        )
                    ],
                    opens_threads=["mystery"],
                    closes_threads=[],
                    chapter_hook="What lies beyond?",
                )
            ]
        )

    provider.complete_json = fake_complete_json  # type: ignore[method-assign]
    outline = await agent.build_outline(
        title="Test Book",
        genre="fiction",
        word_count=3000,
        num_chapters=3,
    )
    assert isinstance(outline, BookOutline)
    assert len(outline.chapters) == 1
    assert outline.chapters[0].title == "The Beginning"


@pytest.mark.asyncio
async def test_build_outline_passes_template_variables():
    provider = FakeProvider()
    captured_messages: list = []

    async def capture_complete_json(**kwargs):
        captured_messages.append(kwargs["messages"][0]["content"])

    provider.complete_json = capture_complete_json  # type: ignore[method-assign]
    config = LLMConfig(model="test-model", api_key="k")
    client = LLMClient(provider, config)
    agent = OrchestratorAgent(client)

    try:
        await agent.build_outline(
            title="My Book",
            genre="nonfiction",
            word_count=5000,
            num_chapters=5,
            style_description="Academic",
        )
    except Exception:
        pass  # capture function doesn't return a BookOutline

    assert len(captured_messages) == 1
    msg = captured_messages[0]
    assert "My Book" in msg
    assert "nonfiction" in msg
    assert "5000" in msg
    assert "Academic" in msg


def test_from_settings_creates_agent():
    agent = OrchestratorAgent.from_settings()
    assert isinstance(agent, OrchestratorAgent)
