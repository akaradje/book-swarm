from pathlib import Path

from jinja2 import Environment, FileSystemLoader

from bookswarm.agents.specialists.base import BaseSpecialist
from bookswarm.config.settings import settings
from bookswarm.core.state import ChapterDraft
from bookswarm.llm.client import LLMClient
from bookswarm.llm.provider import AnthropicProvider
from bookswarm.llm.schemas import LLMConfig

PACING_SYSTEM_PROMPT = (
    "You are a Pacing Agent. You optimize sentence and paragraph rhythm. "
    "You output ONLY valid JSON matching the requested schema. "
    "Vary sentence length (mix short and long). Break paragraphs over 6 "
    "sentences. Ensure the chapter maintains momentum. Preserve all plot "
    "points and key dialogue. Don't change the word count by more than ±5%."
)

_TEMPLATE_DIR = Path(__file__).resolve().parent.parent.parent / "prompts"


class PacingAgent(BaseSpecialist):
    def __init__(self, llm_client: LLMClient) -> None:
        super().__init__(llm_client)
        self._env = Environment(loader=FileSystemLoader(str(_TEMPLATE_DIR)))

    @classmethod
    def from_settings(cls) -> "PacingAgent":
        from bookswarm.llm.provider_factory import create_llm_client
        return cls(create_llm_client(role="worker"))

    async def refine(
        self, chapter: ChapterDraft, style_guide: dict
    ) -> ChapterDraft:
        template = self._env.get_template("specialists/pacing.j2")
        user_message = template.render(
            chapter_num=chapter.chapter_num,
            title=chapter.title,
            content=chapter.content,
            style_guide=style_guide,
        )
        return await self._llm.complete_json(
            output_schema=ChapterDraft,
            system=PACING_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_message}],
        )
