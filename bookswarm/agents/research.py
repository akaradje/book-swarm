import re
from pathlib import Path

from jinja2 import Environment, FileSystemLoader

from bookswarm.agents.schemas import ResearchOutput
from bookswarm.config.settings import settings
from bookswarm.core.state import ChapterDraft
from bookswarm.llm.client import LLMClient
from bookswarm.llm.provider import AnthropicProvider
from bookswarm.llm.schemas import LLMConfig

RESEARCH_SYSTEM_PROMPT = (
    "You are a Research Agent for non-fiction books. You verify factual claims "
    "and provide citations. You output ONLY valid JSON matching the requested "
    "schema. If you cannot verify a claim, mark it as verified=false."
)

_TEMPLATE_DIR = Path(__file__).resolve().parent.parent / "prompts"


def extract_flagged_claims(content: str) -> list[str]:
    claims: list[str] = []
    for match in re.finditer(
        r'"([^"]*requires_citation[^"]*)"',
        content,
        re.IGNORECASE,
    ):
        claims.append(match.group(0))
    for match in re.finditer(
        r'requires_citation\s*:\s*true[^}]*',
        content,
        re.IGNORECASE,
    ):
        claims.append(match.group(0))
    return claims if claims else []


class ResearchAgent:
    def __init__(self, llm_client: LLMClient) -> None:
        self._llm = llm_client
        self._env = Environment(loader=FileSystemLoader(str(_TEMPLATE_DIR)))

    @classmethod
    def from_settings(cls) -> "ResearchAgent":
        from bookswarm.llm.provider_factory import create_llm_client
        return cls(create_llm_client(role="worker"))

    async def verify_chapter(self, chapter: ChapterDraft) -> ResearchOutput:
        claims = extract_flagged_claims(chapter.content)
        if not claims:
            return ResearchOutput()

        template = self._env.get_template("research.j2")
        user_message = template.render(
            chapter_num=chapter.chapter_num,
            title=chapter.title,
            content=chapter.content,
            claims=claims,
        )
        return await self._llm.complete_json(
            output_schema=ResearchOutput,
            system=RESEARCH_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_message}],
        )
