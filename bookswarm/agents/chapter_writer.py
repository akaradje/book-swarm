from pathlib import Path

from jinja2 import Environment, FileSystemLoader

from bookswarm.agents.schemas import ChapterScenePlan
from bookswarm.config.settings import settings
from bookswarm.core.state import ChapterDraft
from bookswarm.llm.client import LLMClient
from bookswarm.llm.provider import AnthropicProvider
from bookswarm.llm.schemas import LLMConfig

WRITER_SYSTEM_PROMPT = (
    "You are a Chapter Writer Agent. You write exactly one chapter. "
    "You follow the style guide exactly. You output ONLY valid JSON "
    "matching the requested schema. You never include explanatory prose."
)

_TEMPLATE_DIR = Path(__file__).resolve().parent.parent / "prompts"


def build_worker_context(
    *,
    chapter_plan: ChapterScenePlan,
    character_snapshots: list[dict],
    open_threads: list[dict],
    style_guide: dict,
    prev_chapter_summary: str = "",
    genre: str = "fiction",
) -> dict:
    if prev_chapter_summary:
        word_count = len(prev_chapter_summary.split())
        assert word_count <= 500, (
            f"prev_chapter_summary exceeds 500 words: {word_count}"
        )
    return {
        "chapter_num": chapter_plan.chapter_num,
        "chapter_title": chapter_plan.title,
        "chapter_plan": chapter_plan,
        "character_snapshots": character_snapshots,
        "open_threads": open_threads,
        "style_guide": style_guide,
        "prev_chapter_summary": prev_chapter_summary,
        "genre": genre,
    }


class ChapterWriterAgent:
    def __init__(self, llm_client: LLMClient) -> None:
        self._llm = llm_client
        self._env = Environment(loader=FileSystemLoader(str(_TEMPLATE_DIR)))

    @classmethod
    def from_settings(cls) -> "ChapterWriterAgent":
        from bookswarm.llm.provider_factory import create_llm_client
        return cls(create_llm_client(role="worker"))

    async def draft_chapter(
        self,
        *,
        chapter_plan: ChapterScenePlan,
        character_snapshots: list[dict],
        open_threads: list[dict],
        style_guide: dict,
        prev_chapter_summary: str = "",
        genre: str = "fiction",
        agent_id: int = 0,
    ) -> ChapterDraft:
        ctx = build_worker_context(
            chapter_plan=chapter_plan,
            character_snapshots=character_snapshots,
            open_threads=open_threads,
            style_guide=style_guide,
            prev_chapter_summary=prev_chapter_summary,
            genre=genre,
        )

        template_name = (
            "fiction/chapter_draft.j2"
            if genre == "fiction"
            else "nonfiction/chapter_draft.j2"
        )
        template = self._env.get_template(template_name)
        user_message = template.render(
            book_title="",  # filled from state in node
            agent_id=agent_id,
            target_words=settings.default_chapter_words,
            **ctx,
        )
        return await self._llm.complete_json(
            output_schema=ChapterDraft,
            system=WRITER_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_message}],
        )
