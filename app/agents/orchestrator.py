from app.schemas.state import State
from app.schemas.models import Plan
from app.prompts.planner_prompt import system_message_gen
from langchain_core.messages import HumanMessage
from app.services.llm_service import llm

def orchestrator(state: State) -> dict:
    
    structured_llm = llm.with_structured_output(Plan)
    
    mode = state.get("mode") or "closed_book"
    evidence = state.get("evidence", []) or []
    
    forced_kind = "news_roundup" if mode == "open_book" else None

    human_message = HumanMessage(
        content=(
            f"Topic: {state['topic']}\n"
            f"Mode: {mode}\n\n"
            f"As-of: {state['as_of']} (recency_days={state['recency_days']})\n"
            f"{'Force blog_kind=news_roundup' if forced_kind else ''}\n\n"
            f"Evidence (ONLY use for fresh claims; may be empty):\n"
            f"{[e.model_dump() for e in evidence][:16]}\n\n"
            f"Instruction: If mode=open_book, your plan must NOT drift into a tutorial."
        )
    )
    
    plan = structured_llm.invoke([system_message_gen, human_message])
    
    if forced_kind:
        plan.blog_kind = "news_roundup"
    
    return {'plan': plan}