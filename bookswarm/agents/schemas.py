from pydantic import BaseModel, Field


class Scene(BaseModel):
    scene_num: int
    description: str
    target_words: int


class ChapterOutline(BaseModel):
    chapter_num: int
    title: str
    core_objective: str
    scenes: list[Scene] = Field(default_factory=list)
    opens_threads: list[str] = Field(default_factory=list)
    closes_threads: list[str] = Field(default_factory=list)
    chapter_hook: str = ""


class BookOutline(BaseModel):
    chapters: list[ChapterOutline]


class SceneBreakdown(BaseModel):
    scene_num: int
    objective: str
    characters_present: list[str] = Field(default_factory=list)
    emotional_arc: str = ""
    description: str
    target_words: int


class ChapterScenePlan(BaseModel):
    chapter_num: int
    title: str
    core_objective: str = ""
    scenes: list[SceneBreakdown] = Field(default_factory=list)
    chapter_hook: str = ""


class CitationVerification(BaseModel):
    claim: str
    verified: bool
    source_url: str = ""
    citation_text: str = ""


class ResearchOutput(BaseModel):
    verifications: list[CitationVerification] = Field(default_factory=list)
