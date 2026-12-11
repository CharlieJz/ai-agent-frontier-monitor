from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path

from agent_frontier.models import Source


@dataclass
class SavedState:
    sources: list[Source]
    yesterday_story_ids: list[str]
    seen_item_keys: list[str]
    last_run_at: datetime | None
    errors: list[str]


def _parse_time(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.fromisoformat(value)


def save_state(
    path: Path,
    sources: list[Source],
    yesterday_story_ids: list[str],
    seen_item_keys: list[str],
    last_run_at: datetime | None,
    errors: list[str] | None = None,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "sources": [asdict(source) for source in sources],
        "yesterday_story_ids": yesterday_story_ids,
        "seen_item_keys": seen_item_keys,
        "last_run_at": last_run_at.isoformat() if last_run_at else None,
        "errors": errors or [],
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def load_state(path: Path) -> SavedState:
    if not path.exists():
        return SavedState([], [], [], None, [])
    payload = json.loads(path.read_text(encoding="utf-8"))
    sources = [Source(**row) for row in payload.get("sources", [])]
    return SavedState(
        sources=sources,
        yesterday_story_ids=list(payload.get("yesterday_story_ids", [])),
        seen_item_keys=list(payload.get("seen_item_keys", [])),
        last_run_at=_parse_time(payload.get("last_run_at")),
        errors=list(payload.get("errors", [])),
    )
