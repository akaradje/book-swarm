from abc import ABC, abstractmethod

from bookswarm.core.state import ChapterDraft, CriticResult
from bookswarm.llm.client import LLMClient


class BaseCritic(ABC):
    def __init__(self, llm_client: LLMClient) -> None:
        self._llm = llm_client

    @abstractmethod
    async def evaluate(
        self, chapter: ChapterDraft, style_guide: dict
    ) -> CriticResult: ...
