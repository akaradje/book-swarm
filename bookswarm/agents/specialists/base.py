from abc import ABC, abstractmethod

from bookswarm.core.state import ChapterDraft
from bookswarm.llm.client import LLMClient


class BaseSpecialist(ABC):
    def __init__(self, llm_client: LLMClient) -> None:
        self._llm = llm_client

    @abstractmethod
    async def refine(
        self, chapter: ChapterDraft, style_guide: dict
    ) -> ChapterDraft: ...
