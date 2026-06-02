from io import BytesIO

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt

from bookswarm.core.state import ChapterDraft


def export_docx(drafts: list[ChapterDraft], metadata: dict) -> bytes:
    doc = Document()

    # Title page
    title = metadata.get("title", "Untitled")
    genre = metadata.get("genre", "fiction")
    heading = doc.add_heading(title, level=0)
    heading.alignment = WD_ALIGN_PARAGRAPH.CENTER

    subtitle = doc.add_paragraph(f"Genre: {genre}")
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER

    total_words = sum(d.word_count for d in drafts)
    word_count_para = doc.add_paragraph(
        f"Chapters: {len(drafts)}  |  Total words: {total_words}"
    )
    word_count_para.alignment = WD_ALIGN_PARAGRAPH.CENTER

    doc.add_page_break()

    # Table of contents
    doc.add_heading("Contents", level=1)
    for draft in sorted(drafts, key=lambda d: d.chapter_num):
        doc.add_paragraph(
            f"Chapter {draft.chapter_num}: {draft.title}",
            style="List Number",
        )
    doc.add_page_break()

    # Chapters
    for draft in sorted(drafts, key=lambda d: d.chapter_num):
        doc.add_heading(
            f"Chapter {draft.chapter_num}: {draft.title}", level=1
        )
        for paragraph in draft.content.split("\n\n"):
            text = paragraph.strip()
            if text:
                doc.add_paragraph(text)
        doc.add_page_break()

    buf = BytesIO()
    doc.save(buf)
    return buf.getvalue()
