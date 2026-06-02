from pathlib import Path

from jinja2 import Environment, FileSystemLoader

from bookswarm.config.settings import settings
from bookswarm.core.state import ChapterDraft
from bookswarm.llm.client import LLMClient
from bookswarm.llm.provider import AnthropicProvider
from bookswarm.llm.schemas import LLMConfig

MERGE_SYSTEM_PROMPT = (
    "You are a Pyramid Merge Agent. You merge two chapter drafts (or chapter "
    "summaries) into a single coherent 500-word summary. You output ONLY the "
    "summary text. No JSON, no markdown fences, no meta-commentary."
)

_TEMPLATE_DIR = Path(__file__).resolve().parent.parent / "prompts"


class PyramidMergeAgent:
    def __init__(self, llm_client: LLMClient) -> None:
        self._llm = llm_client
        self._env = Environment(loader=FileSystemLoader(str(_TEMPLATE_DIR)))
        self.pair_call_count = 0

    @classmethod
    def from_settings(cls) -> "PyramidMergeAgent":
        from bookswarm.llm.provider_factory import create_llm_client
        return cls(create_llm_client(role="worker"))

    async def merge_pair(
        self,
        item_a: str,
        item_b: str,
        *,
        label_a: str = "A",
        label_b: str = "B",
    ) -> str:
        self.pair_call_count += 1
        template = self._env.get_template("merge_summary.j2")
        user_message = template.render(
            item_a=item_a,
            item_b=item_b,
            label_a=label_a,
            label_b=label_b,
        )
        result = await self._llm.complete(
            system=MERGE_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_message}],
            max_tokens=600,
        )
        return result.strip()

    async def pyramid_merge(self, drafts: list[ChapterDraft]) -> str:
        if not drafts:
            return ""
        if len(drafts) == 1:
            return drafts[0].content

        sorted_drafts = sorted(drafts, key=lambda d: d.chapter_num)

        items: list[str] = [
            d.content for d in sorted_drafts if d.content
        ]

        round_num = 0
        while len(items) > 1:
            next_items: list[str] = []
            for i in range(0, len(items), 2):
                if i + 1 < len(items):
                    label_a = f"Ch{round_num}-{i}"
                    label_b = f"Ch{round_num}-{i+1}"
                    merged = await self.merge_pair(
                        items[i], items[i + 1],
                        label_a=label_a,
                        label_b=label_b,
                    )
                    next_items.append(merged)
                else:
                    next_items.append(items[i])
            items = next_items
            round_num += 1

        return items[0]
