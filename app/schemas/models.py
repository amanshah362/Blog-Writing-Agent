from typing import List , Literal , Optional
from pydantic import BaseModel , Field

class Task(BaseModel):
    
    id: int
    title: str
    
    goal: str = Field(..., description="One sentence describing what the reader should be able to do/understand after this section.")
    
    bullets: List[str] = Field(
        ...,
        min_length=3,
        max_length=6,
        description="3–6 concrete, non-overlapping subpoints to cover in this section.",
    )
    
    target_words: int = Field(..., description="The target word count for this section (120–450).")
    
    tags: List[str] = Field(default_factory=list)
    requires_research: bool = False
    requires_citations: bool = False
    requires_code: bool = False
    
    
class Plan(BaseModel):
    blog_title: str
    audience: str = Field(... , description='Who this blog is for.')
    tone: str = Field(... , description='Writing tone (e.g., practical, crisp).')
    blog_kind: Literal["explainer", "tutorial", "news_roundup", "comparison", "system_design"] = "explainer"
    constraints: List[str] = Field(default_factory=list)
    tasks: list[Task]
    
class EvidenceItem(BaseModel):
    title: str
    url: str
    published_at: Optional[str] = Field(
        default=None,
        description="Publish date as YYYY-MM-DD. Use null if missing or unclear; do not guess.",
    )
    snippet: Optional[str] = Field(
        default=None,
        description="Short summary of the relevant facts, max 2-3 sentences",
    )
    source: Optional[str] = Field(
        default=None,
        description="Publisher or website name",
    )

class EvidencePack(BaseModel):
    evidence: list[EvidenceItem] = Field(default_factory=list)
       
class RouterDecision(BaseModel):
    needs_research: bool
    mode: Literal['closed_book', 'hybrid' , 'open_book']
    reason: str
    queries: List[str] = Field(default_factory=list)
    max_results_per_query: int = Field(5, description="How many results to fetch per query (3–8).")