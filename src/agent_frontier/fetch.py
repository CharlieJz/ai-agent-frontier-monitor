from __future__ import annotations

from typing import Protocol

import httpx

from agent_frontier.models import FetchResult

USER_AGENT = "agent-frontier-monitor/0.1 (+https://github.com/agent-frontier)"


class Fetcher(Protocol):
    def get(self, url: str) -> FetchResult: ...


class HttpxFetcher:
    def __init__(self, timeout: float = 30.0) -> None:
        self.timeout = timeout

    def get(self, url: str) -> FetchResult:
        try:
            response = httpx.get(
                url,
                timeout=self.timeout,
                follow_redirects=True,
                headers={
                    "User-Agent": USER_AGENT,
                    "Accept": "application/rss+xml, application/atom+xml, application/xml, text/html, */*",
                },
            )
            if response.status_code >= 400:
                return FetchResult(
                    url=url,
                    status=response.status_code,
                    text="",
                    content_type=response.headers.get("content-type", ""),
                    error=f"HTTP {response.status_code}",
                )
            return FetchResult(
                url=url,
                status=response.status_code,
                text=response.text,
                content_type=response.headers.get("content-type", ""),
            )
        except httpx.HTTPError as exc:
            return FetchResult(url=url, status=0, text="", error=str(exc))
