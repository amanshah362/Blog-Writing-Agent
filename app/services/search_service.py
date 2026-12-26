from typing import Optional
from datetime import date
from langchain_tavily import TavilySearch

def _tavily_search(query: str, max_results: int = 5) -> list[dict]:
    tool = TavilySearch(max_results=max_results)
    response = tool.invoke({"query": query})

    normalized: list[dict] = []

    for r in response.get("results", []):
        normalized.append(
            {
                "title": r.get("title") or "",
                "url": r.get("url") or "",
                "snippet": r.get("content") or "",
                "published_at": r.get("published_date"),
                "source": r.get("source"),
            }
        )

    return normalized

def _iso_to_date(s: Optional[str]) -> Optional[date]:
    if not s:
        return None
    try:
        return date.fromisoformat(s[:10])
    except Exception:
        return None