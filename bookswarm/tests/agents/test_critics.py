import pytest

from bookswarm.agents.critics import ContinuityChecker, FactChecker, ToneAlignment
from bookswarm.core.state import ChapterDraft, CriticResult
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
                "the darkness. The air grew cold and damp.",
        open_threads=["cave mystery"],
        lore_used=["Hero", "Guide"],
        lore_introduced=[{"type": "location", "name": "Dark Cave"}],
    )


def make_client() -> LLMClient:
    provider = FakeProvider()
    config = LLMConfig(model="test-model", api_key="k")
    return LLMClient(provider, config)


@pytest.mark.asyncio
async def test_tone_alignment_pass():
    provider = FakeProvider()
    verdict = CriticResult(pass_=True, score=90, issues=[], corrections=[])

    async def fake_complete_json(**kwargs):
        return verdict

    provider.complete_json = fake_complete_json  # type: ignore[method-assign]
    config = LLMConfig(model="test-model", api_key="k")
    client = LLMClient(provider, config)
    critic = ToneAlignment(client)

    result = await critic.evaluate(make_draft(1), {"tone": "cinematic"})
    assert isinstance(result, CriticResult)
    assert result.pass_ is True
    assert result.score == 90


@pytest.mark.asyncio
async def test_tone_alignment_fail():
    provider = FakeProvider()
    verdict = CriticResult(
        pass_=False,
        score=45,
        issues=["Banned word 'suddenly' found", "POV shift in paragraph 3"],
        corrections=["Replace 'suddenly' with action beat", "Keep third-person limited throughout"],
    )

    async def fake_complete_json(**kwargs):
        return verdict

    provider.complete_json = fake_complete_json  # type: ignore[method-assign]
    config = LLMConfig(model="test-model", api_key="k")
    client = LLMClient(provider, config)
    critic = ToneAlignment(client)

    result = await critic.evaluate(make_draft(1), {"banned_words": "suddenly"})
    assert result.pass_ is False
    assert len(result.issues) == 2
    assert len(result.corrections) == 2


@pytest.mark.asyncio
async def test_continuity_checker_pass():
    provider = FakeProvider()
    verdict = CriticResult(pass_=True, score=95, issues=[], corrections=[])

    async def fake_complete_json(**kwargs):
        return verdict

    provider.complete_json = fake_complete_json  # type: ignore[method-assign]
    config = LLMConfig(model="test-model", api_key="k")
    client = LLMClient(provider, config)
    critic = ContinuityChecker(client)

    result = await critic.evaluate(make_draft(2), {})
    assert result.pass_ is True


@pytest.mark.asyncio
async def test_continuity_checker_fail():
    provider = FakeProvider()
    verdict = CriticResult(
        pass_=False,
        score=30,
        issues=["Character 'Guide' called 'Scout' in paragraph 2", "Cave described as 'dark' in Ch1 but 'lit' here"],
        corrections=["Use 'Guide' consistently", "Reconcile cave lighting with Ch1"],
    )

    async def fake_complete_json(**kwargs):
        return verdict

    provider.complete_json = fake_complete_json  # type: ignore[method-assign]
    config = LLMConfig(model="test-model", api_key="k")
    client = LLMClient(provider, config)
    critic = ContinuityChecker(client)

    result = await critic.evaluate(make_draft(3), {})
    assert result.pass_ is False
    assert result.score == 30


@pytest.mark.asyncio
async def test_fact_checker_verifies():
    provider = FakeProvider()
    verdict = CriticResult(
        pass_=True,
        score=80,
        issues=["Claim '90% of startups fail' needs a source from 2024 or later"],
        corrections=["Add citation from Startup Genome Report 2024"],
    )

    async def fake_complete_json(**kwargs):
        return verdict

    provider.complete_json = fake_complete_json  # type: ignore[method-assign]
    config = LLMConfig(model="test-model", api_key="k")
    client = LLMClient(provider, config)
    critic = FactChecker(client)

    result = await critic.evaluate(make_draft(1), {})
    assert isinstance(result, CriticResult)
    assert result.score == 80


@pytest.mark.asyncio
async def test_critics_are_read_only():
    """Critics must never modify chapter content — they only return a verdict."""
    provider = FakeProvider()
    verdict = CriticResult(
        pass_=False,
        score=50,
        issues=["Tone drift detected"],
        corrections=["Fix the tone in paragraph 1"],
    )

    async def fake_complete_json(**kwargs):
        return verdict

    provider.complete_json = fake_complete_json  # type: ignore[method-assign]
    config = LLMConfig(model="test-model", api_key="k")
    client = LLMClient(provider, config)

    draft = make_draft(1)
    original_content = draft.content
    original_word_count = draft.word_count

    for CriticClass in [ToneAlignment, ContinuityChecker, FactChecker]:
        critic = CriticClass(client)
        await critic.evaluate(draft, {})

    # Content must be unchanged
    assert draft.content == original_content
    assert draft.word_count == original_word_count


def test_tone_alignment_uses_critic_key():
    agent = ToneAlignment.from_settings()
    assert isinstance(agent, ToneAlignment)


def test_continuity_checker_uses_critic_key():
    agent = ContinuityChecker.from_settings()
    assert isinstance(agent, ContinuityChecker)


def test_fact_checker_uses_critic_key():
    agent = FactChecker.from_settings()
    assert isinstance(agent, FactChecker)
