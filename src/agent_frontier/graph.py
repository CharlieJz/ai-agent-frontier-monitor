from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime, timezone
from pathlib import Path
from typing import TypedDict
from urllib.parse import urlsplit

from langgraph.graph import END, START, StateGraph

from agent_frontier.cluster import cluster_stories, mark_new_stories
from agent_frontier.discover import (
    extract_feed_links,
    extract_unknown_homepages,
    should_promote,
    should_reject,
)
from agent_frontier.feeds import parse_feed
from agent_frontier.fetch import Fetcher
from agent_frontier.models import Item, Source, Story
from agent_frontier.normalize import canonical_url, dedup_items, item_identity, recent_items
from agent_frontier.persist import load_state, save_state
from agent_frontier.rank import select_for_page
from agent_frontier.render import render_home
from agent_frontier.score import score_stories
from agent_frontier.sources import load_seed_sources

MAX_NEW_SOURCES = 5
MAX_OUTBOUND_PROBES = 8


class MonitorState(TypedDict, total=False):
    sources: list[Source]
    items: list[Item]
    stories: list[Story]
    selected: list[Story]
    errors: list[str]
    html: str
    yesterday_story_ids: list[str]
    seen_item_keys: list[str]


@dataclass
class RunResult:
    html: str
    selected_titles: list[str]
    errors: list[str]


@dataclass
class Runtime:
    sources_path: Path
    state_path: Path
    site_dir: Path
    fetcher: Fetcher
    now: datetime
    lookback_hours: int = 36


def _host(url: str) -> str:
    host = (urlsplit(url).hostname or "").lower()
    return host[4:] if host.startswith("www.") else host


def _merge_seeds(existing: list[Source], seeds: list[Source]) -> list[Source]:
    merged = {source.id: source for source in existing}
    for seed in seeds:
        if seed.id not in merged:
            merged[seed.id] = seed
        else:
            current = merged[seed.id]
            merged[seed.id] = replace(
                current,
                name=seed.name,
                url=seed.url,
                homepage=seed.homepage or current.homepage,
                enabled=seed.enabled,
            )
    return list(merged.values())


def _add_source(sources: list[Source], url: str, homepage: str, errors: list[str]) -> bool:
    feed_url = canonical_url(url)
    if any(canonical_url(source.url) == feed_url for source in sources):
        return False
    host = _host(feed_url) or _host(homepage)
    if not host:
        return False
    source_id = host
    suffix = 2
    existing_ids = {source.id for source in sources}
    while source_id in existing_ids:
        source_id = f"{host}-{suffix}"
        suffix += 1
    sources.append(
        Source(
            id=source_id,
            name=host,
            url=feed_url,
            homepage=homepage,
            tier="discovered",
            status="probation",
        )
    )
    return True


def load_node(state: MonitorState, ctx: Runtime) -> dict:
    saved = load_state(ctx.state_path)
    seeds = load_seed_sources(ctx.sources_path)
    sources = _merge_seeds(saved.sources, seeds)
    return {
        "sources": sources,
        "errors": [],
        "yesterday_story_ids": saved.yesterday_story_ids,
        "seen_item_keys": saved.seen_item_keys,
        "items": [],
        "stories": [],
        "selected": [],
        "html": "",
    }


def discover_node(state: MonitorState, ctx: Runtime) -> dict:
    sources = list(state.get("sources") or [])
    errors = list(state.get("errors") or [])
    known_hosts = {_host(source.url) for source in sources if source.url}
    known_hosts.update(_host(source.homepage) for source in sources if source.homepage)
    added = 0
    probes = 0

    def consider_page(url: str) -> None:
        nonlocal added, probes
        if added >= MAX_NEW_SOURCES or probes >= MAX_OUTBOUND_PROBES:
            return
        probes += 1
        page = ctx.fetcher.get(url)
        if page.error or page.status >= 400:
            errors.append(f"{url}: {page.error or page.status}")
            return
        for feed in extract_feed_links(page.text, url):
            if added >= MAX_NEW_SOURCES:
                return
            if _add_source(sources, feed, url, errors):
                added += 1

    for source in list(sources):
        if not source.enabled or not source.homepage:
            continue
        page = ctx.fetcher.get(source.homepage)
        if page.error or page.status >= 400:
            errors.append(f"{source.name}: {page.error or page.status}")
            continue
        for feed in extract_feed_links(page.text, source.homepage):
            if added >= MAX_NEW_SOURCES:
                break
            if _add_source(sources, feed, source.homepage, errors):
                added += 1
        for home in extract_unknown_homepages(page.text, source.homepage, known_hosts):
            if added >= MAX_NEW_SOURCES or probes >= MAX_OUTBOUND_PROBES:
                break
            known_hosts.add(_host(home))
            consider_page(home)
    return {"sources": sources, "errors": errors}


def fetch_node(state: MonitorState, ctx: Runtime) -> dict:
    sources = list(state.get("sources") or [])
    errors = list(state.get("errors") or [])
    items: list[Item] = []
    for source in sources:
        if not source.enabled or source.status == "rejected":
            continue
        result = ctx.fetcher.get(source.url)
        source.fetched_count += 1
        if result.error or result.status >= 400:
            source.last_error = result.error or str(result.status)
            errors.append(f"{source.name}: {source.last_error}")
            continue
        source.fetch_success_count += 1
        source.last_error = None
        items.extend(parse_feed(result.text, source))
    return {"sources": sources, "items": items, "errors": errors}


def normalize_node(state: MonitorState, ctx: Runtime) -> dict:
    items = recent_items(list(state.get("items") or []), now=ctx.now, hours=ctx.lookback_hours)
    return {"items": dedup_items(items)}


def cluster_node(state: MonitorState, ctx: Runtime) -> dict:
    stories = cluster_stories(list(state.get("items") or []))
    stories = mark_new_stories(stories, set(state.get("yesterday_story_ids") or []))
    return {"stories": stories}


def score_node(state: MonitorState, ctx: Runtime) -> dict:
    sources = list(state.get("sources") or [])
    by_id = {source.id: source for source in sources}
    selected = select_for_page(score_stories(list(state.get("stories") or []), by_id))
    for story in selected:
        for item in story.items:
            source = by_id.get(item.source_id)
            if source:
                source.relevant_count += 1
    for source in sources:
        if source.status != "probation":
            continue
        source.days_observed += 1
        fetched = max(source.fetched_count, 1)
        relevant_ratio = source.relevant_count / fetched
        success_ratio = source.fetch_success_count / fetched
        if should_promote(source.days_observed, relevant_ratio, success_ratio):
            source.status = "active"
        elif should_reject(source.days_observed, relevant_ratio):
            source.status = "rejected"
    return {"sources": sources, "selected": selected}


def render_node(state: MonitorState, ctx: Runtime) -> dict:
    html = render_home(
        list(state.get("selected") or []),
        generated_at=ctx.now,
        errors=list(state.get("errors") or []),
    )
    ctx.site_dir.mkdir(parents=True, exist_ok=True)
    (ctx.site_dir / "index.html").write_text(html, encoding="utf-8")
    return {"html": html}


def persist_node(state: MonitorState, ctx: Runtime) -> dict:
    selected = list(state.get("selected") or [])
    seen = list(state.get("seen_item_keys") or [])
    for story in selected:
        for item in story.items:
            key = item_identity(item.guid, item.url)
            if key not in seen:
                seen.append(key)
    save_state(
        ctx.state_path,
        sources=list(state.get("sources") or []),
        yesterday_story_ids=[story.id for story in selected],
        seen_item_keys=seen,
        last_run_at=ctx.now,
        errors=list(state.get("errors") or []),
    )
    return {"seen_item_keys": seen, "yesterday_story_ids": [story.id for story in selected]}


def build_graph(ctx: Runtime):
    graph = StateGraph(MonitorState)
    graph.add_node("load", lambda state: load_node(state, ctx))
    graph.add_node("discover", lambda state: discover_node(state, ctx))
    graph.add_node("fetch", lambda state: fetch_node(state, ctx))
    graph.add_node("normalize", lambda state: normalize_node(state, ctx))
    graph.add_node("cluster", lambda state: cluster_node(state, ctx))
    graph.add_node("score", lambda state: score_node(state, ctx))
    graph.add_node("render", lambda state: render_node(state, ctx))
    graph.add_node("persist", lambda state: persist_node(state, ctx))
    graph.add_edge(START, "load")
    graph.add_edge("load", "discover")
    graph.add_edge("discover", "fetch")
    graph.add_edge("fetch", "normalize")
    graph.add_edge("normalize", "cluster")
    graph.add_edge("cluster", "score")
    graph.add_edge("score", "render")
    graph.add_edge("render", "persist")
    graph.add_edge("persist", END)
    return graph.compile()


def run_monitor(
    sources_path: Path,
    state_path: Path,
    site_dir: Path,
    fetcher: Fetcher,
    now: datetime | None = None,
) -> RunResult:
    ctx = Runtime(
        sources_path=sources_path,
        state_path=state_path,
        site_dir=site_dir,
        fetcher=fetcher,
        now=now or datetime.now(timezone.utc),
    )
    app = build_graph(ctx)
    final = app.invoke({})
    selected = list(final.get("selected") or [])
    return RunResult(
        html=final.get("html") or "",
        selected_titles=[story.title for story in selected],
        errors=list(final.get("errors") or []),
    )
