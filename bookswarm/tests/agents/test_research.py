import pytest

from bookswarm.agents.research import ResearchAgent, extract_flagged_claims
from bookswarm.agents.schemas import CitationVerification, ResearchOutput
from bookswarm.core.state import ChapterDraft
from bookswarm.llm.client import LLMClient
from bookswarm.llm.schemas import LLMConfig
from bookswarm.tests.llm.test_client import FakeProvider


def make_client() -> LLMClient:
    provider = FakeProvider()
    config = LLMConfig(model="test-model", api_key="k")
    return LLMClient(provider, config)


@pytest.mark.asyncio
async def test_research_returns_citation_list():
    provider = FakeProvider()
    output = ResearchOutput(
        verifications=[
            CitationVerification(
                claim="90% of startups fail",
                verified=True,
                source_url="https://example.com/startup-stats",
                citation_text="Startup Failure Report, 2024",
            )
        ]
    )

    async def fake_complete_json(**kwargs):
        return output

    provider.complete_json = fake_complete_json  # type: ignore[method-assign]
    config = LLMConfig(model="test-model", api_key="k")
    client = LLMClient(provider, config)
    agent = ResearchAgent(client)

    chapter = ChapterDraft(
        chapter_num=1,
        title="Business Realities",
        word_count=500,
        content='A study found that 90% of startups fail. This requires requires_citation: true verification.',
        open_threads=[],
        lore_used=[],
        lore_introduced=[],
    )
    result = await agent.verify_chapter(chapter)
    assert isinstance(result, ResearchOutput)
    assert len(result.verifications) == 1
    assert result.verifications[0].verified is True


@pytest.mark.asyncio
async def test_research_handles_no_flagged_claims():
    provider = FakeProvider()
    agent = ResearchAgent(make_client())

    chapter = ChapterDraft(
        chapter_num=2,
        title="Safe Content",
        word_count=300,
        content="All claims in this chapter are opinions, not facts.",
        open_threads=[],
        lore_used=[],
        lore_introduced=[],
    )
    result = await agent.verify_chapter(chapter)
    assert isinstance(result, ResearchOutput)
    assert result.verifications == []


def test_extract_flagged_claims_finds_requires_citation():
    content = '{"claim": "data", "requires_citation": true}'
    claims = extract_flagged_claims(content)
    assert len(claims) >= 1


def test_extract_flagged_claims_empty_when_none():
    content = "This is just plain text without any flagged claims."
    claims = extract_flagged_claims(content)
    assert claims == []
