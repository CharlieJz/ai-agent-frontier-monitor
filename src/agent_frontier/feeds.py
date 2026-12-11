from __future__ import annotations

from datetime import datetime, timezone

import feedparser

from agent_frontier.models import Item, Source


def _published_at(entry: object) -> datetime | None:
    parsed = getattr(entry, "published_parsed", None) or getattr(entry, "updated_parsed", None)
    if not parsed:
        return None
    return datetime(*parsed[:6], tzinfo=timezone.utc)


def parse_feed(text: str, source: Source) -> list[Item]:
    parsed = feedparser.parse(text)
    items: list[Item] = []
    for entry in parsed.entries:
        link = getattr(entry, "link", "") or ""
        guid = getattr(entry, "id", None) or getattr(entry, "guid", None)
        summary = getattr(entry, "summary", "") or getattr(entry, "description", "") or ""
        title = getattr(entry, "title", "") or link
        items.append(
            Item(
                title=title,
                url=link,
                source_id=source.id,
                source_name=source.name,
                published_at=_published_at(entry),
                summary=summary,
                guid=str(guid) if guid else None,
            )
        )
    return items
