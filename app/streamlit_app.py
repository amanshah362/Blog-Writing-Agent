"""Streamlit frontend for the Blog Writing Agent.

Run (from the project root):  streamlit run streamlit_app.py
"""

import html
import re
import sys
import time
import traceback
from datetime import date, datetime
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

import blog_store

# Find the folder that contains app/graph/build_graph.py
HERE = Path(__file__).resolve().parent
PROJECT_ROOT = next(
    (p for p in [HERE, *HERE.parents, *HERE.glob("*/")] if (p / "app" / "graph" / "build_graph.py").is_file()),
    None,
)
if PROJECT_ROOT:
    sys.path.insert(0, str(PROJECT_ROOT))
    # Load API keys from app/.env (before the graph is imported)
    load_dotenv(PROJECT_ROOT / "app" / ".env")

st.set_page_config(page_title="Blog Writing Agent", page_icon="✍️", layout="wide")

st.markdown(
    """
<style>
.block-container {max-width: 1100px; padding-top: 3rem;}
.card {border: 1px solid rgba(128,128,128,.25); border-radius: 12px;
       padding: 14px 16px; margin-bottom: 10px; overflow-wrap: anywhere;}
.card h4 {margin: 0 0 4px 0; padding: 0; font-size: 1rem;}
.muted {opacity: .65; font-size: .85rem;}
.chip {display: inline-block; border-radius: 999px; padding: 2px 12px; margin: 0 6px 6px 0;
       background: rgba(79,70,229,.12); border: 1px solid rgba(79,70,229,.35); font-size: .85rem;}
@media (max-width: 640px) {.block-container {padding-left: 1rem; padding-right: 1rem;}}
</style>
""",
    unsafe_allow_html=True,
)

NODE_LABELS = {
    "router": "Routing",
    "research": "Research",
    "orchestrator": "Planning",
    "worker": "Writing section",
    "reducer": "Assembling blog",
}


def esc(value) -> str:
    return html.escape(str(value or ""))


def first(item: dict, *keys):
    """Value of the first key that exists (field names can differ)."""
    for key in keys:
        if item.get(key):
            return item[key]
    return ""


# ---------- tab renderers (no widgets inside, so live redraw is safe) ----------

def render_plan(record: dict):
    routing, plan = record.get("routing") or {}, record.get("plan")
    if not routing and not plan:
        st.info("The plan will appear here." if record.get("status") != "running" else "⏳ Routing...")
        return

    if routing:
        st.subheader("Routing decision")
        chips = [f"Mode: {routing.get('mode') or '-'}",
                 f"Research: {'Yes' if routing.get('needs_research') else 'No'}"]
        if routing.get("recency_days"):
            chips.append(f"Recency: {routing['recency_days']} days")
        st.markdown("".join(f'<span class="chip">{esc(c)}</span>' for c in chips), unsafe_allow_html=True)

        queries = routing.get("queries") or []
        if isinstance(queries, str):
            queries = [queries]
        if queries:
            st.subheader("Search queries")
            st.markdown("\n".join(f"- {esc(q)}" for q in queries))

    if not plan:
        if record.get("status") == "running":
            st.caption("⏳ Building the outline...")
        return

    st.subheader("Section outline")
    st.markdown(f"**{esc(first(plan, 'blog_title', 'title'))}**")
    meta = [f"{k.replace('_', ' ').title()}: {v}" for k, v in plan.items()
            if k not in ("blog_title", "title", "tasks", "sections") and isinstance(v, (str, int)) and v]
    if meta:
        st.caption(" · ".join(meta))

    for number, task in enumerate(first(plan, "tasks", "sections") or [], 1):
        if not isinstance(task, dict):
            st.markdown(f"{number}. {esc(task)}")
            continue
        with st.expander(f"{number}. {first(task, 'title', 'heading', 'name') or 'Section'}"):
            goal = first(task, "goal", "description", "brief")
            if goal:
                st.markdown(esc(goal))
            for bullet in task.get("bullets") or []:
                st.markdown(f"- {esc(bullet)}")
            if task.get("target_words"):
                st.caption(f"Target: {task['target_words']} words")


def render_evidence(record: dict):
    items = record.get("evidence") or []
    if not items:
        if record.get("status") == "running":
            st.info("⏳ Waiting for sources (they appear here if research is needed).")
        else:
            st.info("No sources were used for this blog.")
        return

    st.caption(f"{len(items)} sources")
    for item in items:
        url = str(first(item, "url", "link", "source_url"))
        title = esc(first(item, "title", "name") or url or "Untitled")
        if url.startswith(("http://", "https://")):
            title = f'<a href="{esc(url)}" target="_blank" rel="noopener">{title}</a>'
        published = esc(first(item, "published_at", "published_date", "date") or "Date unknown")
        snippet = esc(first(item, "snippet", "content", "summary", "text"))[:500]
        st.markdown(
            f'<div class="card"><h4>{title}</h4>'
            f'<div class="muted">{published} · {esc(url)}</div><div>{snippet}</div></div>',
            unsafe_allow_html=True,
        )


def render_logs(record: dict):
    if record.get("error"):
        st.error(record["error"])
    logs = record.get("logs") or []
    if logs:
        st.code("\n".join(logs), language="log", wrap_lines=True)
    else:
        st.info("Logs will appear here.")


def render_preview(record: dict):
    final = record.get("final")
    if not final:
        if record.get("status") == "running":
            st.info("⏳ Writing the blog...")
        elif record.get("status") in ("error", "interrupted"):
            st.error("The blog could not be completed. See the Logs tab for the reason.")
        else:
            st.info("The blog will appear here.")
        return

    title = next((line[2:] for line in final.splitlines() if line.startswith("# ")), record["topic"])
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", title).strip() or "blog"
    if record.get("status") != "running":
        st.download_button("⬇️ Download Markdown", final, file_name=f"{name}.md", mime="text/markdown")
    with st.container(border=True):
        st.markdown(final)


# ---------- graph run ----------

def generate(record: dict, slots: dict, status):
    """Stream the graph and update the tabs on every event."""
    started = {}       # task id -> (node, start time)
    done_sections = 0

    def log(message: str, level: str = "INFO"):
        record["logs"].append(f"{datetime.now():%H:%M:%S} [{level}] {message}")

    def refresh(*names):
        renderers = {"plan": render_plan, "evidence": render_evidence, "logs": render_logs}
        for name in names or renderers:
            with slots[name].container():
                renderers[name](record)

    try:
        log(f"Run started: {record['topic']!r} (as of {record['as_of']})")
        refresh()
        with slots["preview"].container():
            render_preview(record)

        from app.graph.build_graph import app as graph

        initial_state = {
            "topic": record["topic"],
            "mode": "",
            "needs_research": False,
            "queries": [],
            "evidence": [],
            "plan": None,
            "as_of": record["as_of"],
            "recency_days": 7,
            "sections": [],
            "final": "",
        }

        # max_concurrency: limit parallel LLM calls to avoid rate limits
        for event in graph.stream(initial_state, config={"max_concurrency": 3}, stream_mode="tasks"):
            node = event["name"]
            label = NODE_LABELS.get(node, node)

            if "result" not in event and "error" not in event:  # node start
                started[event["id"]] = (node, time.time())
                log(f"{node}: started")
                status.update(label=f"{label}...")
                refresh("logs")
                continue

            _, began = started.pop(event["id"], (node, time.time()))
            if event.get("error"):
                log(f"{node}: failed: {event['error']}", "ERROR")
                refresh("logs")
                continue

            result = dict(event.get("result") or {})
            log(f"{node}: done in {time.time() - began:.1f}s")

            for key in ("mode", "needs_research", "queries", "recency_days"):
                if key in result:
                    record["routing"][key] = blog_store.to_plain(result[key])
            if "evidence" in result:
                record["evidence"] = blog_store.to_plain(result["evidence"] or [])
                log(f"{len(record['evidence'])} sources collected")
            if result.get("plan") is not None:
                record["plan"] = blog_store.to_plain(result["plan"])
                log(f"Plan ready: {len(first(record['plan'], 'tasks', 'sections') or [])} sections")
            if node == "worker":
                done_sections += 1
                total = len(first(record["plan"] or {}, "tasks", "sections") or [])
                log(f"Sections written: {done_sections}/{total or '?'}")
            if result.get("final"):
                record["final"] = result["final"]

            refresh()

        if not record["final"]:
            raise RuntimeError("The graph finished but returned no 'final' output.")

        record["status"] = "done"
        log("Run completed")
        status.update(label="Blog is ready", state="complete")

    except Exception as exc:
        record["status"] = "error"
        record["error"] = f"{type(exc).__name__}: {exc}"
        for node, _ in started.values():
            log(f"{node}: did not finish", "ERROR")
        log(record["error"], "ERROR")
        record["logs"].append(traceback.format_exc())
        status.update(label="Generation failed", state="error")

    finally:
        # Save the partial record even if the page is closed or rerun
        if record["status"] == "running":
            record["status"] = "interrupted"
        blog_store.save(record)


# ---------- page ----------

if PROJECT_ROOT is None:
    st.error(f"app/graph/build_graph.py was not found. Put streamlit_app.py in the project folder. It is currently in: {HERE}")
    st.stop()

state = st.session_state
state.setdefault("current", None)
state.setdefault("pending", None)
busy = state.pending is not None

with st.sidebar:
    st.header("📚 Past blogs")
    if st.button("➕ New blog", width="stretch", disabled=busy):
        state.current = None
        st.rerun()

    blogs = blog_store.list_blogs()
    if not blogs:
        st.caption("No saved blogs yet.")
    for blog in blogs:
        icon = {"done": "✅", "error": "❌"}.get(blog.get("status"), "⚠️")
        label = f"{icon} {blog['topic'][:45]}"
        when = blog["created_at"][:16].replace("T", " ")
        active = bool(state.current) and state.current["id"] == blog["id"]
        if st.button(label, key=f"open-{blog['id']}", help=when, width="stretch",
                     type="primary" if active else "secondary", disabled=busy):
            state.current = blog
            st.rerun()

st.title("✍️ Blog Writing Agent")
st.caption("Enter a topic. The agent will research, plan and write the blog.")

with st.form("generate"):
    left, right = st.columns([3, 1])
    topic = left.text_input("Topic", placeholder="e.g. How LangGraph works", disabled=busy)
    as_of = right.date_input("As of", value=date.today(), disabled=busy)
    submitted = st.form_submit_button("Generate Blog", type="primary", disabled=busy)

if submitted:
    if not topic.strip():
        st.warning("Please enter a topic first.")
    else:
        state.pending = blog_store.new_record(topic.strip(), as_of.isoformat())
        state.current = state.pending
        st.rerun()  # rerun so the buttons become disabled

status_area = st.empty()
record = state.current

if record is None:
    st.info("Enter a topic to create a new blog, or open a past one from the sidebar.")
else:
    if not busy:
        st.markdown(f"**{esc(record['topic'])}**" + (f" · as of {record['as_of']}" if record["as_of"] else ""))
    tabs = st.tabs(["🧭 Plan", "🔎 Evidence", "📝 Preview", "📜 Logs"])
    slots = {}
    for name, tab in zip(("plan", "evidence", "preview", "logs"), tabs):
        with tab:
            slots[name] = st.empty()

    if busy:
        try:
            with status_area.status("Starting...", expanded=False) as status:
                generate(record, slots, status)
        finally:
            state.pending = None
        st.rerun()  # re-enable buttons and show the download button
    else:
        if record.get("status") == "error":
            status_area.error(f"Generation failed: {record['error']}")
        elif record.get("status") in ("running", "interrupted"):
            status_area.warning("This run was interrupted.")
        renderers = {"plan": render_plan, "evidence": render_evidence,
                     "preview": render_preview, "logs": render_logs}
        for name, render in renderers.items():
            with slots[name].container():
                render(record)