from app.schemas.state import State
from app.schemas.models import Plan , Task , EvidenceItem
from app.prompts.writer_prompt import system_message_md
from langgraph.types import Send
from langchain_core.messages import HumanMessage
from app.services.llm_service import llm
import re
from pathlib import Path

def fanout(state: State):
    return [
        Send(
            "worker",
            {
                "task": task.model_dump(),
                "topic": state["topic"],
                "mode": state["mode"],
                "as_of": state["as_of"],
                "recency_days": state["recency_days"],
                "plan": state["plan"].model_dump(),
                "evidence": [e.model_dump() for e in state.get("evidence", [])],
            },
        )
        for task in state["plan"].tasks
    ]

def worker(payload: dict) -> dict:
    
    task = Task(**payload["task"])
    plan = Plan(**payload["plan"])
    topic = payload['topic']
    evidence = [EvidenceItem(**e) for e in payload.get('evidence',[])]
    mode = payload.get('mode', 'closed_book')
    as_of = payload.get("as_of")
    recency_days = payload.get("recency_days")
    
    bullets_text = "\n- " + "\n- ".join(task.bullets)
    
    evidence_text = ""
    if evidence:
        evidence_text = "\n".join(
            f"- {e.title} | {e.url} | {e.published_at or 'date:unknown'}".strip()
            for e in evidence[:20]
        )
    
    system_message = system_message_md
    
    human_message = HumanMessage(
        content = (
            f"Blog title: {plan.blog_title}\n"
            f"Audience: {plan.audience}\n"
            f"Tone: {plan.tone}\n"
            f"Blog kind: {plan.blog_kind}\n"
            f"Constraints: {plan.constraints}\n"
            f"Topic: {topic}\n"
            f"Mode: {mode}\n\n"
            f"As-of: {as_of} (recency_days={recency_days})\n\n"
            f"Section title: {task.title}\n"
            f"Goal: {task.goal}\n"
            f"Target words: {task.target_words}\n"
            f"Tags: {task.tags}\n"
            f"requires_research: {task.requires_research}\n"
            f"requires_citations: {task.requires_citations}\n"
            f"requires_code: {task.requires_code}\n"
            f"Bullets:{bullets_text}\n\n"
            f"Evidence (ONLY use these URLs when citing):\n{evidence_text}\n"
        )
    )
    
    section_content = llm.invoke([system_message, human_message]).content[0]['text'].strip()
    
    return {'sections': [(task.id , section_content)]}

def reducer(state: State) -> dict:
    plan = state["plan"]
    if plan is None:
        raise ValueError("Reducer called without a plan.")

    ordered_sections = [md for _, md in sorted(state["sections"], key=lambda x: x[0])]
    body = "\n\n".join(ordered_sections).strip()
    final_md = f"# {plan.blog_title}\n\n{body}\n"

    safe_name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '', plan.blog_title).strip() or "blog"

    blogs_dir = Path(__file__).resolve().parents[2] / "blogs"
    blogs_dir.mkdir(exist_ok=True)

    output_path = blogs_dir / f"{safe_name}.md"
    output_path.write_text(final_md, encoding="utf-8")

    print(f"Saved: {output_path} ({len(final_md)} characters)")

    return {"final": final_md, "file_path": str(output_path)}