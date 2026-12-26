<div align="center">

# ✍️ Blog Writing Agent

**Turn a single topic into a structured blog post with an agentic LangGraph workflow.**

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-1C3C3C?style=for-the-badge&logo=langchain&logoColor=white)
![Gemini](https://img.shields.io/badge/Google_Gemini-8E75B2?style=for-the-badge&logo=googlegemini&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)
![Pydantic](https://img.shields.io/badge/Pydantic-E92063?style=for-the-badge&logo=pydantic&logoColor=white)

[Features](#-features) • [Architecture](#-architecture) • [Tech Stack](#-tech-stack) • [Quick Start](#-quick-start) • [Usage](#-usage)

</div>

---

## 📖 Overview

Blog Writing Agent takes a topic and a reference date, decides whether it needs web research, plans an outline, writes every section in parallel and merges them into one Markdown article. A Streamlit interface shows each step while it happens.

## ✨ Features

| | Feature | Description |
|:-:|---|---|
| 🧭 | **Smart routing** | Decides whether web research is needed |
| 🔎 | **Research with sources** | Shows title, link, date and snippet |
| 🗂️ | **Planning first** | Builds a section outline before writing |
| ⚡ | **Parallel writing** | One worker per section |
| 📡 | **Live progress** | Plan, Evidence and Logs update during generation |
| 📥 | **Export** | Download the blog as Markdown |
| 📚 | **History** | Reopen past blogs with their plan, evidence and logs |

## 🧱 Architecture

```mermaid
flowchart TD
    U([👤 Topic + as-of date]):::io --> R{🧭 Router<br/>Research needed?}:::decision
    R -->|Yes| RS[🔎 Research]:::node
    R -->|No| O[🗂️ Orchestrator]:::node
    RS -->|Evidence| O
    subgraph P [⚡ Parallel writing]
        W1[✍️ Worker 1]:::worker
        W2[✍️ Worker 2]:::worker
        W3[✍️ Worker N]:::worker
    end
    O --> W1 & W2 & W3
    W1 & W2 & W3 --> RD[🧩 Reducer]:::node
    RD --> F([📄 Markdown blog]):::io
    classDef io fill:#4F46E5,stroke:#3730A3,color:#fff
    classDef decision fill:#FEF3C7,stroke:#D97706,color:#111
    classDef node fill:#EEF2FF,stroke:#6366F1,color:#111
    classDef worker fill:#ECFDF5,stroke:#10B981,color:#111
```

### Compiled LangGraph

<div align="center">
  <img src="graph.png" alt="Compiled LangGraph" width="220">
</div>

### Nodes

| Node | File | What it does | Updates |
|---|---|---|---|
| Router | `app/agents/router.py` | Picks the mode, decides on research and prepares queries | `mode`, `needs_research`, `queries` |
| Research | `app/agents/research.py` | Searches the web and collects sources | `evidence` |
| Orchestrator | `app/agents/orchestrator.py` | Builds the title and section tasks | `plan` |
| Worker | `app/agents/worker.py` | Writes one section | `sections` |
| Reducer | `app/agents/worker.py` | Sorts the sections, builds the blog and saves it | `final` |

### Request flow

```mermaid
sequenceDiagram
    actor User
    participant UI as Streamlit UI
    participant G as LangGraph
    participant S as Gemini and Search
    participant D as blogs folder

    User->>UI: Enter topic and date
    UI->>G: Stream the graph
    loop Every node
        G->>S: Call model or search
        S-->>G: Response
        G-->>UI: Node status and output
        UI-->>User: Update Plan, Evidence and Logs
    end
    G->>D: Save the Markdown blog
    UI->>D: Save the run history
    UI-->>User: Preview and download
```

<details>
<summary><b>Shared graph state</b> (click to expand)</summary>

All nodes share one state, defined in `app/schemas/state.py`.

| Field | Purpose |
|---|---|
| `topic` | Blog topic |
| `mode` | Routing mode |
| `needs_research` | Whether to run research |
| `queries` | Search queries |
| `evidence` | Collected sources |
| `plan` | Blog outline |
| `as_of` | Reference date |
| `recency_days` | How recent sources should be |
| `sections` | Written sections, combined from all workers |
| `final` | Finished Markdown |

</details>

## 🧰 Tech Stack

| Layer | Technology | Role |
|---|---|---|
| Language | Python | Core application |
| Agent orchestration | LangGraph | State graph, conditional routing, parallel workers |
| LLM framework | LangChain | Messages and model integration |
| LLM | Google Gemini (`langchain-google-genai`) | Routing, planning and writing |
| Web search | Tavily | Collects sources for research |
| Data models | Pydantic | Structured plan and evidence |
| Web UI | Streamlit | Live progress, preview and history |
| Configuration | python-dotenv | Loads API keys from `.env` |
| Storage | Markdown and JSON files | Blogs and run history |

## 📁 Project Structure

```text
.
├── app/
│   ├── agents/        # router, research, orchestrator, worker
│   ├── graph/         # LangGraph definition
│   ├── prompts/       # prompt templates
│   ├── schemas/       # state and data models
│   ├── services/      # LLM and search clients
│   ├── main.py        # command line entry point
│   └── show_graph.py  # exports the graph diagram
├── graph.png          # compiled graph diagram
├── blog_store.py      # saves and loads past blogs
├── streamlit_app.py   # web interface
└── requirements.txt
```

## 🚀 Quick Start

The commands below use Windows PowerShell.

1. Clone the repository and open the project folder.

2. Create and activate a virtual environment:

   ```powershell
   python -m venv blogenv
   .\blogenv\Scripts\Activate.ps1
   ```

   On macOS or Linux, use `source blogenv/bin/activate`.

3. Install the dependencies:

   ```powershell
   pip install -r requirements.txt
   ```

4. Create `app/.env` with your API keys:

   ```env
   GOOGLE_API_KEY=your_google_api_key
   TAVILY_API_KEY=your_tavily_api_key
   ```

## 💻 Usage

Run all commands from the project root.

**Web interface**

```powershell
streamlit run streamlit_app.py
```

Then open http://localhost:8501.

**Command line**

```powershell
python -m app.main
```

**Export the graph diagram**

```powershell
python -m app.show_graph
```

## 📄 Output

Blogs are saved as Markdown files in the `blogs/` folder. The web interface also stores each run in `blogs/history/`. Both are excluded from Git.

## 🩺 Troubleshooting

| Problem | Fix |
|---|---|
| `No module named 'app'` | Run commands from the project root, and use `python -m app.main`. |
| `API key required` | Check that `app/.env` exists and contains your key. |
| `429` or quota errors | You hit the API rate limit. Wait and try again. |

## 🤝 Contributing

Issues and pull requests are welcome. Please open an issue to discuss major changes first.

---

<div align="center">

⭐ **If you find this project useful, give it a star.**

</div>