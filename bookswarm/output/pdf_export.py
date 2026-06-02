from html import escape

from bookswarm.core.state import ChapterDraft


def _get_weasyprint():
    import weasyprint
    return weasyprint


def drafts_to_html(drafts: list[ChapterDraft], metadata: dict) -> str:
    title = escape(metadata.get("title", "Untitled"))
    genre = escape(metadata.get("genre", "fiction"))
    total_words = sum(d.word_count for d in drafts)

    parts = [
        "<!DOCTYPE html>",
        '<html lang="en">',
        "<head>",
        '<meta charset="utf-8">',
        f"<title>{title}</title>",
        "<style>",
        "body { font-family: Georgia, serif; max-width: 40em; margin: auto; padding: 2em; }",
        "h1 { text-align: center; margin-top: 2em; }",
        ".title-page { text-align: center; margin-bottom: 3em; }",
        ".chapter { page-break-before: always; }",
        "</style>",
        "</head>",
        "<body>",
        f'<div class="title-page">',
        f"<h1>{title}</h1>",
        f"<p>Genre: {genre}</p>",
        f"<p>Chapters: {len(drafts)} | Total words: {total_words}</p>",
        "</div>",
    ]

    for draft in sorted(drafts, key=lambda d: d.chapter_num):
        parts.append(f'<div class="chapter">')
        parts.append(
            f"<h1>Chapter {draft.chapter_num}: {escape(draft.title)}</h1>"
        )
        for paragraph in draft.content.split("\n\n"):
            text = paragraph.strip()
            if text:
                parts.append(f"<p>{escape(text)}</p>")
        parts.append("</div>")

    parts.append("</body></html>")
    return "\n".join(parts)


def export_pdf(html_content: str) -> bytes:
    weasyprint = _get_weasyprint()
    return weasyprint.HTML(string=html_content).write_pdf()
