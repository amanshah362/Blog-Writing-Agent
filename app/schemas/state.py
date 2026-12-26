from typing import TypedDict , Annotated , Optional , List
from app.schemas.models import EvidenceItem , Plan
import operator

    
    
class State(TypedDict):
    topic: str
    
    # routing / mode
    mode: str
    needs_research: bool
    queries: str
    evidence: List[EvidenceItem]
    plan: Optional[Plan]
    
    # recency control
    as_of: str  
    recency_days: int
    
    # workers
    sections: Annotated[List[tuple[int,str]] , operator.add]
    final: str
    