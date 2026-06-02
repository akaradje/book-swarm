import pytest

from bookswarm.agents.chapter_writer import build_worker_context
from bookswarm.agents.schemas import ChapterScenePlan, SceneBreakdown


def make_plan(chapter_num: int = 1) -> ChapterScenePlan:
    return ChapterScenePlan(
        chapter_num=chapter_num,
        title="Test Chapter",
        core_objective="Introduce hero",
        scenes=[
            SceneBreakdown(
                scene_num=1,
                objective="Open with action",
                characters_present=["Hero"],
                emotional_arc="tension to relief",
                description="The hero enters the cave.",
                target_words=500,
            )
        ],
        chapter_hook="What lies in the darkness?",
    )


def test_context_contains_only_whitelisted_fields():
    ctx = build_worker_context(
        chapter_plan=make_plan(1),
        character_snapshots=[{"name": "Alice", "description": "Hero"}],
        open_threads=[{"description": "Find artifact", "opened_ch": 1}],
        style_guide={"tone": "cinematic", "pov": "third-person"},
        prev_chapter_summary="Previously, the hero prepared for the journey.",
        genre="fiction",
    )

    allowed_keys = {
        "chapter_num", "chapter_title", "chapter_plan",
        "character_snapshots", "open_threads", "style_guide",
        "prev_chapter_summary", "genre",
    }
    assert set(ctx.keys()) == allowed_keys


def test_prev_chapter_summary_enforces_word_limit():
    long_summary = "word " * 501  # 501 words
    with pytest.raises(AssertionError, match="exceeds 500 words"):
        build_worker_context(
            chapter_plan=make_plan(1),
            character_snapshots=[],
            open_threads=[],
            style_guide={},
            prev_chapter_summary=long_summary,
        )


def test_prev_chapter_summary_accepts_500_words():
    exact_500 = "word " * 500
    ctx = build_worker_context(
        chapter_plan=make_plan(1),
        character_snapshots=[],
        open_threads=[],
        style_guide={},
        prev_chapter_summary=exact_500,
    )
    assert ctx["prev_chapter_summary"] == exact_500


def test_empty_prev_summary_allowed():
    ctx = build_worker_context(
        chapter_plan=make_plan(1),
        character_snapshots=[],
        open_threads=[],
        style_guide={},
        prev_chapter_summary="",
    )
    assert ctx["prev_chapter_summary"] == ""


def test_context_contains_no_full_drafts_reference():
    """Verify context dict has no key that could contain full chapter text."""
    ctx = build_worker_context(
        chapter_plan=make_plan(2),
        character_snapshots=[],
        open_threads=[],
        style_guide={},
        prev_chapter_summary="Short summary.",
    )
    forbidden_keys = {"drafts", "outline", "merged_content", "state", "critic_results", "retry_counts"}
    assert not (set(ctx.keys()) & forbidden_keys)


def test_function_signature_has_no_state_param():
    """Verify build_worker_context cannot accept state/drafts/outline."""
    import inspect
    sig = inspect.signature(build_worker_context)
    param_names = set(sig.parameters.keys())
    forbidden = {"state", "drafts", "outline", "merged_content", "book_state"}
    assert not (param_names & forbidden), (
        f"build_worker_context has forbidden params: {param_names & forbidden}"
    )
