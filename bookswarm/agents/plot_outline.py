from pathlib import Path

from jinja2 import Environment, FileSystemLoader

from bookswarm.agents.schemas import ChapterScenePlan
from bookswarm.config.settings import settings
from bookswarm.llm.client import LLMClient
from bookswarm.llm.provider import AnthropicProvider
from bookswarm.llm.schemas import LLMConfig

PLOT_OUTLINE_SYSTEM_PROMPT = (
    "You are a Plot Outline Agent. You expand high-level chapter outlines "
    "into detailed scene-by-scene breakdowns. You output ONLY valid JSON "
    "matching the requested schema. You never include explanatory prose."
)

_TEMPLATE_DIR = Path(__file__).resolve().parent.parent / "prompts"


class PlotOutlineAgent:
    def __init__(self, llm_client: LLMClient) -> None:
        self._llm = llm_client
        self._env = Environment(loader=FileSystemLoader(str(_TEMPLATE_DIR)))

    @classmethod
    def from_settings(cls) -> "PlotOutlineAgent":
        from bookswarm.llm.provider_factory import create_llm_client
        return cls(create_llm_client(role="worker"))

    async def expand_chapter(
        self,
        chapter_outline: dict,
        *,
        book_title: str = "",
        genre: str = "fiction",
        style_description: str = "",
    ) -> ChapterScenePlan:
        template = self._env.get_template("plot_outline.j2")
        user_message = template.render(
            book_title=book_title,
            genre=genre,
            style_description=style_description,
            chapter_outline=chapter_outline,
        )
        return await self._llm.complete_json(
            output_schema=ChapterScenePlan,
            system=PLOT_OUTLINE_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_message}],
        )
