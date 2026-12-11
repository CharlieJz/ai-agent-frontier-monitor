from __future__ import annotations

import re

from agent_frontier.models import Item, Story
from agent_frontier.normalize import canonical_url


def _normalized_title(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", title.lower()).strip()


def cluster_stories(items: list[Item]) -> list[Story]:
    by_url: dict[str, list[Item]] = {}
    url_order: list[str] = []
    for item in items:
        key = canonical_url(item.url)
        if key not in by_url:
            by_url[key] = []
            url_order.append(key)
        by_url[key].append(item)

    stories: list[Story] = []
    title_index: dict[str, int] = {}
    for url in url_order:
        group = by_url[url]
        title_key = _normalized_title(group[0].title)
        if title_key and title_key in title_index:
            stories[title_index[title_key]].items.extend(group)
            continue
        story = Story(
            id=url,
            title=group[0].title,
            canonical_url=url,
            items=list(group),
        )
        if title_key:
            title_index[title_key] = len(stories)
        stories.append(story)
    return stories


def mark_new_stories(stories: list[Story], yesterday_ids: set[str]) -> list[Story]:
    for story in stories:
        story.is_new = story.id not in yesterday_ids
    return stories
