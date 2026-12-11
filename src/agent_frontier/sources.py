from __future__ import annotations

from pathlib import Path

import yaml

from agent_frontier.models import Source


def load_seed_sources(path: Path) -> list[Source]:
    payload = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    sources: list[Source] = []
    for row in payload.get("sources", []):
        sources.append(
            Source(
                id=str(row["id"]),
                name=str(row["name"]),
                url=str(row["url"]),
                homepage=row.get("homepage"),
                tier="seed",
                status="seed",
                enabled=bool(row.get("enabled", True)),
            )
        )
    return sources
