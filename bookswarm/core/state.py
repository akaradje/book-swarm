from typing import Literal, Optional

from pydantic import BaseModel, Field
from typing_extensions import TypedDict


class ChapterDraft(BaseModel):
    chapter_num: int
    title: str = ""
    word_count: int = 0
    content: str = ""
    open_threads: list[str] = Field(default_factory=list)
    lore_used: list[str] = Field(default_factory=list)
    lore_introduced: list[dict] = Field(default_factory=list)
    status: Literal["draft", "reviewing", "approved"] = "draft"


class CriticResult(BaseModel):
    pass_: bool = Field(default=True, alias="pass")
    score: int = Field(default=100, ge=0, le=100)
    issues: list[str] = Field(default_factory=list)
    corrections: list[str] = Field(default_factory=list)

    model_config = {"populate_by_name": True}


class BookState(TypedDict, total=False):
    book_id: str
    title: str
    genre: Literal["fiction", "nonfiction"]
    style_guide: dict
    outline: list[dict]
    drafts: dict[int, ChapterDraft]
    lore_state: dict
    critic_results: dict[int, CriticResult]
    retry_counts: dict[int, int]
    merged_content: Optional[str]
    status: Literal["outlining", "drafting", "reviewing", "done"]
