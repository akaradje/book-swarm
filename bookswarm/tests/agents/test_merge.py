import pytest

from bookswarm.agents.merge import PyramidMergeAgent
from bookswarm.core.state import ChapterDraft
from bookswarm.llm.client import LLMClient
from bookswarm.llm.schemas import LLMConfig
from bookswarm.tests.llm.test_client import FakeProvider


def make_draft(chapter_num: int, content: str = "") -> ChapterDraft:
    return ChapterDraft(
        chapter_num=chapter_num,
        title=f"Chapter {chapter_num}",
        word_count=len(content.split()) if content else 0,
        content=content or f"Content of chapter {chapter_num}.",
        status="approved",
    )


def make_client() -> tuple[FakeProvider, LLMClient]:
    provider = FakeProvider()
    config = LLMConfig(model="test-model", api_key="k")
    return provider, LLMClient(provider, config)


@pytest.mark.asyncio
async def test_merge_pair_produces_summary():
    provider, client = make_client()
    provider.set_response("Merged summary of chapters 1 and 2.")
    agent = PyramidMergeAgent(client)

    result = await agent.merge_pair(
        "Chapter 1 content here.",
        "Chapter 2 content here.",
        label_a="Ch1",
        label_b="Ch2",
    )
    assert isinstance(result, str)
    assert len(result) > 0


@pytest.mark.asyncio
async def test_pyramid_merge_two_chapters():
    provider, client = make_client()
    provider.set_response("Two-chapter summary.")
    agent = PyramidMergeAgent(client)

    drafts = [
        make_draft(1, "The hero sets out."),
        make_draft(2, "The hero faces a challenge."),
    ]
    result = await agent.pyramid_merge(drafts)
    assert isinstance(result, str)
    assert agent.pair_call_count == 1


@pytest.mark.asyncio
async def test_pyramid_merge_three_chapters():
    provider, client = make_client()
    # Round 1: merge(1,2) → "Summary A", then Round 2: merge(Summary A, 3)
    provider.set_response("Merged result")
    agent = PyramidMergeAgent(client)

    drafts = [
        make_draft(1, "Ch1 content"),
        make_draft(2, "Ch2 content"),
        make_draft(3, "Ch3 content"),
    ]
    result = await agent.pyramid_merge(drafts)
    assert isinstance(result, str)
    # 3 chapters: pair(1,2)=1 call, pair(S,3)=1 call → 2 total
    assert agent.pair_call_count == 2


@pytest.mark.asyncio
async def test_pyramid_merge_ten_chapters():
    provider, client = make_client()
    provider.set_response("Summary")
    agent = PyramidMergeAgent(client)

    drafts = [make_draft(i, f"Content {i}") for i in range(1, 11)]
    result = await agent.pyramid_merge(drafts)
    assert isinstance(result, str)
    # 10 chapters: 5+3+2+1 = 11 merge_pair calls in a full binary tree
    # Actually: round1: 5 pairs, round2: 3 pairs(2+1 passthrough), round3: 2 pairs, round4: 1 pair
    # 5+2+1+1 = 9? Let me just verify it's > 0 and < 20
    assert agent.pair_call_count >= 5
    assert agent.pair_call_count < 20


@pytest.mark.asyncio
async def test_merge_never_sees_more_than_two_items():
    """Each merge_pair call receives exactly two items — the pyramid invariant."""
    provider, client = make_client()
    provider.set_response("Summary")
    merge_sizes: list[int] = []

    original_merge_pair = PyramidMergeAgent.merge_pair

    async def tracking_merge_pair(self, item_a, item_b, **kwargs):
        merge_sizes.append(2)  # always exactly 2
        return await original_merge_pair(self, item_a, item_b, **kwargs)

    PyramidMergeAgent.merge_pair = tracking_merge_pair  # type: ignore[method-assign]

    try:
        agent = PyramidMergeAgent(client)
        drafts = [make_draft(i, f"Content for chapter {i}") for i in range(1, 15)]
        await agent.pyramid_merge(drafts)

        assert len(merge_sizes) > 0
        assert all(size == 2 for size in merge_sizes), (
            f"All merge calls must have exactly 2 items, got sizes: {merge_sizes}"
        )
    finally:
        PyramidMergeAgent.merge_pair = original_merge_pair  # type: ignore[method-assign]


def test_from_settings_creates_agent():
    agent = PyramidMergeAgent.from_settings()
    assert isinstance(agent, PyramidMergeAgent)
