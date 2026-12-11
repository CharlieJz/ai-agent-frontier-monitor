from __future__ import annotations

from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup

from agent_frontier.normalize import canonical_url

_FEED_TYPES = {
    "application/rss+xml",
    "application/atom+xml",
    "application/xml",
    "text/xml",
}


def _host(url: str) -> str:
    host = (urlsplit(url).hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    return host


def extract_feed_links(html: str, base_url: str) -> list[str]:
    soup = BeautifulSoup(html, "lxml")
    found: list[str] = []
    seen: set[str] = set()
    for tag in soup.find_all("link"):
        rel = {part.lower() for part in tag.get("rel", [])}
        mime = (tag.get("type") or "").split(";")[0].strip().lower()
        href = tag.get("href")
        if "alternate" not in rel or mime not in _FEED_TYPES or not href:
            continue
        absolute = canonical_url(urljoin(base_url, href))
        if absolute in seen:
            continue
        seen.add(absolute)
        found.append(absolute)
    return found


def extract_unknown_homepages(
    html: str,
    base_url: str,
    known_hosts: set[str],
) -> list[str]:
    soup = BeautifulSoup(html, "lxml")
    known = {_host(f"https://{host}") if "://" not in host else _host(host) for host in known_hosts}
    known.add(_host(base_url))
    found: list[str] = []
    seen: set[str] = set()
    for tag in soup.find_all("a"):
        href = tag.get("href") or ""
        if not href.startswith("http://") and not href.startswith("https://"):
            continue
        host = _host(href)
        if not host or host in known or host in seen:
            continue
        seen.add(host)
        found.append(f"https://{host}")
    return found


def should_promote(
    days_observed: int,
    relevant_ratio: float,
    fetch_success_ratio: float,
) -> bool:
    return days_observed >= 3 and relevant_ratio >= 0.2 and fetch_success_ratio >= 0.8


def should_reject(days_observed: int, relevant_ratio: float) -> bool:
    return days_observed >= 7 and relevant_ratio < 0.05
