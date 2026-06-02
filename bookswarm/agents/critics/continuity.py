from pathlib import Path

from jinja2 import Environment, FileSystemLoader

from bookswarm.agents.critics.base import BaseCritic
from bookswarm.config.settings import settings
from bookswarm.core.state import ChapterDraft, CriticResult
from bookswarm.llm.client import LLMClient
from bookswarm.llm.provider import AnthropicProvider
from bookswarm.llm.schemas import LLMConfig

CONTINUITY_SYSTEM_PROMPT = (
    "You are a Continuity Checker Critic. You cross-reference a chapter draft "
    "against the book's lore database and report conflicts. "
    "You output ONLY valid JSON."
)

_TEMPLATE_DIR = Path(__file__).resolve().parent.parent.parent / "prompts"


class ContinuityChecker(BaseCritic):
    def __init__(self, llm_client: LLMClient) -> None:
        super().__init__(llm_client)
        self._env = Environment(loader=FileSystemLoader(str(_TEMPLATE_DIR)))

    @classmethod
    def from_settings(cls) -> "ContinuityChecker":
        from bookswarm.llm.provider_factory import create_llm_client
        return cls(create_llm_client(role="critic"))

    async def evaluate(
        self, chapter: ChapterDraft, style_guide: dict
    ) -> CriticResult:
        template = self._env.get_template("critic_continuity.j2")
        user_message = template.render(
            chapter_num=chapter.chapter_num,
            title=chapter.title,
            content=chapter.content,
            characters_used=chapter.lore_used,
            open_threads=chapter.open_threads,
        )
        return await self._llm.complete_json(
            output_schema=CriticResult,
            system=CONTINUITY_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_message}],
        )
