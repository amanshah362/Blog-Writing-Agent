from datetime import date
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")

from app.graph.build_graph import app as graph 



def run(topic: str) -> dict:
    initial_state = {
        "topic": topic,
        "mode": "",
        "needs_research": False,
        "queries": [],
        "evidence": [],
        "plan": None,
        "as_of": date.today().isoformat(),
        "recency_days": 7,
        "sections": [],
        "final": "",
    }

    return graph.invoke(initial_state)


def main():
    topic = input("Enter blog topic: ").strip()
    if not topic:
        print("Topic cannot be empty.")
        return

    print("\nGenerating blog...\n")
    result = run(topic)

    blog = result.get("final", "")
    if not blog:
        print("No final output was generated.")
        return

    print(blog)

    output_file = Path("blog.md")
    output_file.write_text(blog, encoding="utf-8")
    print(f"\nSaved to {output_file.resolve()}")


if __name__ == "__main__":
    main()