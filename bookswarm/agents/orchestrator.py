from pathlib import Path

from jinja2 import Environment, FileSystemLoader

from bookswarm.agents.schemas import BookOutline
from bookswarm.config.settings import settings
from bookswarm.llm.client import LLMClient
from bookswarm.llm.provider import AnthropicProvider
from bookswarm.llm.schemas import LLMConfig

ORCHESTRATOR_SYSTEM_PROMPT = (
    "You are an Executive Editor. You decompose book concepts into "
    "detailed structured outlines. You output ONLY valid JSON matching "
    "the requested schema. You never include explanatory prose."
)

_TEMPLATE_DIR = Path(__file__).resolve().parent.parent / "prompts"


class OrchestratorAgent:
    def __init__(self, llm_client: LLMClient) -> None:
        self._llm = llm_client
        self._env = Environment(loader=FileSystemLoader(str(_TEMPLATE_DIR)))

    @classmethod
    def from_settings(cls) -> "OrchestratorAgent":
        from bookswarm.llm.provider_factory import create_llm_client
        return cls(create_llm_client(role="worker"))

    async def build_outline(
        self,
        *,
        title: str,
        genre: str,
        word_count: int,
        num_chapters: int,
        style_description: str = "",
    ) -> BookOutline:
        template = self._env.get_template("orchestrator_architecture.j2")
        user_message = template.render(
            title=title,
            genre=genre,
            word_count=word_count,
            num_chapters=num_chapters,
            style_description=style_description,
        )
        return await self._llm.complete_json(
            output_schema=BookOutline,
            system=ORCHESTRATOR_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_message}],
        )
