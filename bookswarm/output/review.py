from bookswarm.core.state import ChapterDraft, CriticResult


def generate_review_summary(
    flagged_chapters: list[int],
    drafts: dict[int, ChapterDraft],
) -> str:
    lines = ["Human Review Required", "=" * 24, ""]
    for ch_num in sorted(flagged_chapters):
        draft = drafts.get(ch_num)
        title = draft.title if draft else "Unknown"
        lines.append(f"Chapter {ch_num}: {title}")
        if draft and draft.open_threads:
            lines.append(f"  Open threads: {', '.join(draft.open_threads)}")
        lines.append("")
    lines.append(
        f"Total chapters flagged: {len(flagged_chapters)}"
    )
    return "\n".join(lines)


def build_review_payload(
    book_id: str,
    chapter_num: int,
    draft: ChapterDraft,
    critic_result: CriticResult,
) -> dict:
    return {
        "book_id": book_id,
        "chapter_num": chapter_num,
        "title": draft.title,
        "status": draft.status,
        "critic_score": critic_result.score,
        "issues": critic_result.issues,
        "corrections": critic_result.corrections,
        "content_preview": draft.content[:500],
        "action": "approve_or_request_revision",
    }
