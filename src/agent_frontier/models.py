from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal


SourceStatus = Literal["seed", "probation", "active", "rejected"]
SourceTier = Literal["seed", "discovered"]


@dataclass(frozen=True)
class Item:
    title: str
    url: str
    source_id: str
    source_name: str
    published_at: datetime | None = None
    summary: str = ""
    guid: str | None = None


@dataclass
class Source:
    id: str
    name: str
    url: str
    homepage: str | None = None
    tier: SourceTier = "seed"
    status: SourceStatus = "seed"
    days_observed: int = 0
    relevant_count: int = 0
    fetched_count: int = 0
    fetch_success_count: int = 0
    last_error: str | None = None
    enabled: bool = True


@dataclass
class Story:
    id: str
    title: str
    canonical_url: str
    items: list[Item] = field(default_factory=list)
    topic: str = "工程实践"
    is_new: bool = False
    score: float = 0.0


@dataclass(frozen=True)
class FetchResult:
    url: str
    status: int
    text: str
    content_type: str = ""
    error: str | None = None
