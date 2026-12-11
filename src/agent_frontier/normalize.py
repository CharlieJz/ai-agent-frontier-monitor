from __future__ import annotations

from datetime import datetime, timedelta
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from agent_frontier.models import Item

_TRACKING_PARAMS = {
    "fbclid",
    "gclid",
    "ref",
    "referrer",
}


def canonical_url(url: str) -> str:
    parts = urlsplit(url.strip())
    host = parts.hostname or ""
    host = host.lower()
    if host.startswith("www."):
        host = host[4:]
    if parts.port:
        host = f"{host}:{parts.port}"
    query = []
    for key, value in parse_qsl(parts.query, keep_blank_values=True):
        lowered = key.lower()
        if lowered.startswith("utm_") or lowered in _TRACKING_PARAMS:
            continue
        query.append((key, value))
    path = parts.path.rstrip("/") or "/"
    if path != "/" and path.endswith("/"):
        path = path.rstrip("/")
    scheme = (parts.scheme or "https").lower()
    return urlunsplit((scheme, host, path if path != "/" else "", urlencode(query), ""))


def item_identity(guid: str | None, url: str) -> str:
    if guid and guid.strip():
        return guid.strip()
    return canonical_url(url)


def recent_items(items: list[Item], now: datetime, hours: int = 36) -> list[Item]:
    cutoff = now - timedelta(hours=hours)
    kept: list[Item] = []
    for item in items:
        if item.published_at is None or item.published_at >= cutoff:
            kept.append(item)
    return kept


def dedup_items(items: list[Item]) -> list[Item]:
    seen: set[str] = set()
    kept: list[Item] = []
    for item in items:
        key = item_identity(item.guid, item.url)
        if key in seen:
            continue
        seen.add(key)
        kept.append(item)
    return kept
