import pytest
from langgraph.graph.state import CompiledStateGraph

from bookswarm.core.graph import build_graph
from bookswarm.core.nodes import flag_for_human_review, route_critique
from bookswarm.core.state import BookState, ChapterDraft, CriticResult


def test_graph_compiles():
    graph = build_graph()
    assert isinstance(graph, CompiledStateGraph)


@pytest.mark.asyncio
async def test_dry_run_entry_to_end():
    graph = build_graph()
    initial: BookState = {
        "book_id": "test-1",
        "title": "Test Book",
        "genre": "fiction",
        "style_guide": {},
        "outline": [],
        "drafts": {},
        "lore_state": {},
        "critic_results": {},
        "retry_counts": {},
        "status": "outlining",
    }
    result = await graph.ainvoke(initial)
    assert result["status"] == "done"


def test_route_critique_all_pass():
    state: BookState = {
        "book_id": "test",
        "title": "T",
        "genre": "fiction",
        "critic_results": {
            1: CriticResult(pass_=True, score=90),
            2: CriticResult(pass_=True, score=85),
        },
        "retry_counts": {},
    }
    result = route_critique(state)
    assert result == "pass"


def test_route_critique_retry():
    state: BookState = {
        "book_id": "test",
        "title": "T",
        "genre": "fiction",
        "critic_results": {
            1: CriticResult(pass_=False, score=40, issues=["bad tone"]),
        },
        "retry_counts": {1: 0},
    }
    result = route_critique(state)
    assert result == "retry"
    assert state["retry_counts"][1] == 1


def test_route_critique_flag_human_review():
    state: BookState = {
        "book_id": "test",
        "title": "T",
        "genre": "fiction",
        "critic_results": {
            1: CriticResult(pass_=False, score=20, issues=["lore conflict"]),
        },
        "retry_counts": {1: 3},  # already at max
    }
    result = route_critique(state)
    assert result == "pass"
    assert 1 in state.get("human_review_flagged", [])


def test_route_critique_empty_resources():
    state: BookState = {
        "book_id": "test",
        "title": "T",
        "genre": "fiction",
        "critic_results": {},
        "retry_counts": {},
    }
    result = route_critique(state)
    assert result == "pass"


def test_chapter_draft_defaults():
    draft = ChapterDraft(chapter_num=1)
    assert draft.status == "draft"
    assert draft.word_count == 0
    assert draft.content == ""
    assert draft.open_threads == []


def test_critic_result_json_alias():
    data = {"pass": True, "score": 95, "issues": [], "corrections": []}
    result = CriticResult.model_validate(data)
    assert result.pass_ is True
    assert result.score == 95
    serialized = result.model_dump(by_alias=True)
    assert serialized["pass"] is True
