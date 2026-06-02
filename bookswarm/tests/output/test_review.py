from bookswarm.core.state import ChapterDraft, CriticResult
from bookswarm.output.review import build_review_payload, generate_review_summary


def test_generate_review_summary_includes_flagged():
    drafts = {
        2: ChapterDraft(chapter_num=2, title="Ch2", word_count=100, content="...", status="draft"),
        5: ChapterDraft(chapter_num=5, title="Ch5", word_count=100, content="...", status="draft"),
    }
    summary = generate_review_summary([2, 5], drafts)
    assert "Chapter 2: Ch2" in summary
    assert "Chapter 5: Ch5" in summary
    assert "2" in summary


def test_generate_review_summary_handles_missing_drafts():
    summary = generate_review_summary([3], {})
    assert "Chapter 3" in summary
    assert "Unknown" in summary


def test_build_review_payload_has_expected_keys():
    draft = ChapterDraft(
        chapter_num=1,
        title="Test",
        word_count=100,
        content="Chapter content here.",
        open_threads=["mystery"],
        status="draft",
    )
    critic = CriticResult(
        pass_=False,
        score=45,
        issues=["Tone drift"],
        corrections=["Fix tone in paragraph 1"],
    )
    payload = build_review_payload("book-123", 1, draft, critic)
    assert payload["book_id"] == "book-123"
    assert payload["chapter_num"] == 1
    assert payload["critic_score"] == 45
    assert len(payload["issues"]) == 1
    assert "content_preview" in payload
    assert payload["action"] == "approve_or_request_revision"
