from typing import Optional , List
from datetime import timedelta , date
from langchain_core.messages import HumanMessage
from app.schemas.models import EvidencePack , EvidenceItem
from app.schemas.state import State
from app.services.search_service import _tavily_search , _iso_to_date
from app.prompts.research_prompt import research_system_message
from app.services.llm_service import llm

    
def research_node(state: State) -> dict:
    
    queries = (state.get("queries", []) or [])
    max_results = 6
    
    raw_result: List[dict] = []
    
    for q in queries:
        raw_result.extend(_tavily_search(q , max_results = max_results))
        
    if not raw_result:
        return{'evidence': []}
    
    extractor = llm.with_structured_output(EvidencePack)
    
    pack = extractor.invoke(
        [
            research_system_message,
            HumanMessage(content = (
                f"As-of date: {state['as_of']}\n"
                    f"Recency days: {state['recency_days']}\n\n"
                    f"Raw results:\n{raw_result}"
            ))
        ]
    )
    
    dedup = {}
    
    for e in pack.evidence:
        if e.url:
            dedup[e.url] = e
            
    evidence = list(dedup.values())
    
    # HARD RECENCY FILTER for open_book weekly roundup:
    # keep only items with a parseable ISO date and within the window.
    mode = state.get("mode", "closed_book")
    if mode == "open_book":
        as_of = date.fromisoformat(state["as_of"])
        cutoff = as_of - timedelta(days=int(state["recency_days"]))
        fresh: List[EvidenceItem] = []
        for e in evidence:
            d = _iso_to_date(e.published_at)
            if d and d >= cutoff:
                fresh.append(e)
        evidence = fresh
            
    return {'evidence' : evidence}