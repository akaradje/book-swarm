from pathlib import Path

from jinja2 import Environment, FileSystemLoader

from bookswarm.agents.specialists.base import BaseSpecialist
from bookswarm.config.settings import settings
from bookswarm.core.state import ChapterDraft
from bookswarm.llm.client import LLMClient
from bookswarm.llm.provider import AnthropicProvider
from bookswarm.llm.schemas import LLMConfig

SENSORY_SYSTEM_PROMPT = (
    "You are a Sensory Layer Agent. You enrich fiction scenes with sensory "
    "detail. You output ONLY valid JSON matching the requested schema. "
    "Add sight, sound, smell, texture where impactful. Don't overdo it — "
    "target 2-3 sensory additions per scene. Preserve all plot points."
)

_TEMPLATE_DIR = Path(__file__).resolve().parent.parent.parent / "prompts"


class SensoryLayer(BaseSpecialist):
    def __init__(self, llm_client: LLMClient) -> None:
        super().__init__(llm_client)
        self._env = Environment(loader=FileSystemLoader(str(_TEMPLATE_DIR)))

    @classmethod
    def from_settings(cls) -> "SensoryLayer":
        from bookswarm.llm.provider_factory import create_llm_client
        return cls(create_llm_client(role="worker"))

    async def refine(
        self, chapter: ChapterDraft, style_guide: dict
    ) -> ChapterDraft:
        template = self._env.get_template("specialists/sensory.j2")
        user_message = template.render(
            chapter_num=chapter.chapter_num,
            title=chapter.title,
            content=chapter.content,
            style_guide=style_guide,
        )
        return await self._llm.complete_json(
            output_schema=ChapterDraft,
            system=SENSORY_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_message}],
        )
