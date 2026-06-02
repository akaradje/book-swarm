import zipfile
from io import BytesIO

from bookswarm.core.state import ChapterDraft
from bookswarm.output.docx_export import export_docx


def make_drafts() -> list[ChapterDraft]:
    return [
        ChapterDraft(
            chapter_num=1,
            title="The Beginning",
            word_count=50,
            content="It was a dark and stormy night. The hero set out on a journey.\n\n"
                     "The road ahead was uncertain, but determination burned bright.",
            status="approved",
        ),
        ChapterDraft(
            chapter_num=2,
            title="The Middle",
            word_count=50,
            content="Halfway through the journey, doubts crept in. The hero paused.\n\n"
                     "Memories of home flickered like distant candles.",
            status="approved",
        ),
    ]


def test_export_docx_returns_bytes():
    result = export_docx(make_drafts(), {"title": "Test Book", "genre": "fiction"})
    assert isinstance(result, bytes)
    assert len(result) > 0


def test_export_docx_valid_docx():
    result = export_docx(make_drafts(), {"title": "Test Book", "genre": "fiction"})
    # DOCX files are ZIP archives starting with PK
    assert result[:2] == b"PK"


def test_export_docx_contains_chapter_titles():
    result = export_docx(make_drafts(), {"title": "Test Book", "genre": "fiction"})
    # Open the ZIP and check the document XML for chapter titles
    with zipfile.ZipFile(BytesIO(result)) as zf:
        doc_xml = zf.read("word/document.xml").decode("utf-8")
    assert "The Beginning" in doc_xml
    assert "The Middle" in doc_xml


def test_export_docx_empty_drafts():
    result = export_docx([], {"title": "Empty Book", "genre": "nonfiction"})
    assert isinstance(result, bytes)
    assert len(result) > 0
    assert result[:2] == b"PK"
