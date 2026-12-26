from app.schemas.state import State
from app.schemas.models import RouterDecision
from app.prompts.router_prompt import ROUTER_SYSTEM
from langchain_core.messages import HumanMessage
from app.services.llm_service import llm

def router_node(state: State) -> dict:
    
    topic = state['topic']
    decider = llm.with_structured_output(RouterDecision)
    
    decision = decider.invoke(
        [
            ROUTER_SYSTEM,
            HumanMessage(content=f"Topic: {topic}\nAs-of date: {state['as_of']}")
            
        ]
    )
    
    if decision.mode == "open_book":
        recency_days = 7
    elif decision.mode == "hybrid":
        recency_days = 45
    else:
        recency_days = 3650
    
    return {
        "needs_research": decision.needs_research,
        "mode": decision.mode,
        "queries": decision.queries,
        "recency_days": recency_days
    }

def route_next(state: State) -> dict:
    return 'research' if state['needs_research'] else ['orchestrator']