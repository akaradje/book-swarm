import pytest

from bookswarm.core.state import ChapterDraft
from bookswarm.output.pdf_export import drafts_to_html, export_pdf

try:
    import weasyprint  # noqa: F401
    WEASYPRINT_AVAILABLE = True
except OSError:
    WEASYPRINT_AVAILABLE = False


def make_drafts() -> list[ChapterDraft]:
    return [
        ChapterDraft(
            chapter_num=1,
            title="Test Chapter",
            word_count=30,
            content="This is the content of chapter one. It has a few sentences.",
            status="approved",
        ),
    ]


@pytest.mark.skipif(not WEASYPRINT_AVAILABLE, reason="WeasyPrint GTK3 not installed")
def test_export_pdf_returns_bytes():
    html = drafts_to_html(make_drafts(), {"title": "Test", "genre": "fiction"})
    result = export_pdf(html)
    assert isinstance(result, bytes)
    assert len(result) > 0


@pytest.mark.skipif(not WEASYPRINT_AVAILABLE, reason="WeasyPrint GTK3 not installed")
def test_export_pdf_valid_pdf():
    html = drafts_to_html(make_drafts(), {"title": "Test", "genre": "fiction"})
    result = export_pdf(html)
    assert result[:5] == b"%PDF-"


def test_drafts_to_html_contains_content():
    html = drafts_to_html(make_drafts(), {"title": "My Book", "genre": "fiction"})
    assert "My Book" in html
    assert "Test Chapter" in html
    assert "This is the content" in html
    assert "<!DOCTYPE html>" in html


def test_drafts_to_html_escapes_special_chars():
    draft = ChapterDraft(
        chapter_num=1,
        title='Test & <Hello>',
        word_count=10,
        content="Safe content here.",
        status="approved",
    )
    html = drafts_to_html([draft], {"title": "Book", "genre": "fiction"})
    assert "&amp;" in html


def test_drafts_to_html_empty_drafts():
    html = drafts_to_html([], {"title": "Empty", "genre": "fiction"})
    assert "Chapters: 0" in html
