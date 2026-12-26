"""Save and load past blogs (inside the blogs/ folder)."""

import json
import re
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BLOGS_DIR = ROOT / "blogs"
HISTORY_DIR = BLOGS_DIR / "history"


def to_plain(value):
    """Convert Pydantic models and tuples into JSON-friendly data."""
    if hasattr(value, "model_dump"):
        return to_plain(value.model_dump())
    if isinstance(value, dict):
        return {str(k): to_plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [to_plain(v) for v in value]
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return str(value)


def new_record(topic: str, as_of: str) -> dict:
    now = datetime.now()
    slug = re.sub(r"[^\w]+", "-", topic.lower()).strip("-")[:40] or "blog"
    return {
        "id": f"{now:%Y%m%d-%H%M%S-%f}-{slug}",
        "created_at": now.isoformat(timespec="seconds"),
        "topic": topic,
        "as_of": as_of,
        "status": "running",  # running | done | error | interrupted
        "error": "",
        "routing": {},
        "plan": None,
        "evidence": [],
        "logs": [],
        "final": "",
    }


def save(record: dict) -> None:
    HISTORY_DIR.mkdir(parents=True, exist_ok=True)
    path = HISTORY_DIR / f"{record['id']}.json"
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def list_blogs() -> list[dict]:
    """Newest first. Includes older .md files that have no history record."""
    records = []
    for path in HISTORY_DIR.glob("*.json"):
        try:
            records.append(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            continue  # skip a corrupted file

    known = {r.get("final", "").strip() for r in records}
    for path in BLOGS_DIR.glob("*.md"):
        try:
            text = path.read_text(encoding="utf-8")
            created = datetime.fromtimestamp(path.stat().st_mtime)
        except (OSError, UnicodeDecodeError):
            continue
        if text.strip() in known:
            continue
        records.append({
            **new_record(path.stem, ""),
            "id": f"md-{path.stem}",
            "created_at": created.isoformat(timespec="seconds"),
            "status": "done",
            "final": text,
        })

    return sorted(records, key=lambda r: r.get("created_at", ""), reverse=True)