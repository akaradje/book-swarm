from pathlib import Path

from jinja2 import Environment, FileSystemLoader

from bookswarm.agents.critics.base import BaseCritic
from bookswarm.config.settings import settings
from bookswarm.core.state import ChapterDraft, CriticResult
from bookswarm.llm.client import LLMClient
from bookswarm.llm.provider import AnthropicProvider
from bookswarm.llm.schemas import LLMConfig

TONE_SYSTEM_PROMPT = (
    "You are a Tone Alignment Critic. You compare a chapter draft against "
    "the book's Style Guide and report deviations. You output ONLY valid JSON."
)

_TEMPLATE_DIR = Path(__file__).resolve().parent.parent.parent / "prompts"


class ToneAlignment(BaseCritic):
    def __init__(self, llm_client: LLMClient) -> None:
        super().__init__(llm_client)
        self._env = Environment(loader=FileSystemLoader(str(_TEMPLATE_DIR)))

    @classmethod
    def from_settings(cls) -> "ToneAlignment":
        from bookswarm.llm.provider_factory import create_llm_client
        return cls(create_llm_client(role="critic"))

    async def evaluate(
        self, chapter: ChapterDraft, style_guide: dict
    ) -> CriticResult:
        template = self._env.get_template("critic_tone.j2")
        user_message = template.render(
            chapter_num=chapter.chapter_num,
            title=chapter.title,
            content=chapter.content,
            style_guide=style_guide,
        )
        return await self._llm.complete_json(
            output_schema=CriticResult,
            system=TONE_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_message}],
        )
