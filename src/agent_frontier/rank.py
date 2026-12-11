from __future__ import annotations

from agent_frontier.models import Story

PAGE_LIMIT = 30
MAX_PER_SOURCE = 8


def _source_id(story: Story) -> str:
    return story.items[0].source_id if story.items else story.id


def select_for_page(
    stories: list[Story],
    limit: int = PAGE_LIMIT,
    max_per_source: int = MAX_PER_SOURCE,
) -> list[Story]:
    ranked = sorted(stories, key=lambda story: (not story.is_new, -story.score, story.title.lower()))
    selected: list[Story] = []
    counts: dict[str, int] = {}
    for story in ranked:
        source = _source_id(story)
        if counts.get(source, 0) >= max_per_source:
            continue
        selected.append(story)
        counts[source] = counts.get(source, 0) + 1
        if len(selected) >= limit:
            break
    return selected
