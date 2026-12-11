from datetime import datetime, timezone

from agent_frontier.cluster import cluster_stories, mark_new_stories
from agent_frontier.models import Item


def _item(title: str, url: str, source_id: str = "a", guid: str | None = None) -> Item:
    return Item(
        title=title,
        url=url,
        source_id=source_id,
        source_name=source_id,
        published_at=datetime(2026, 12, 10, tzinfo=timezone.utc),
        guid=guid,
    )


def test_cluster_stories_merges_same_canonical_url():
    stories = cluster_stories(
        [
            _item("MCP launch", "https://openai.com/index/mcp?utm_source=x", "openai"),
            _item("MCP launch copy", "https://www.openai.com/index/mcp", "hn"),
        ]
    )
    assert len(stories) == 1
    assert stories[0].canonical_url == "https://openai.com/index/mcp"
    assert len(stories[0].items) == 2


def test_cluster_stories_merges_near_identical_titles_from_different_urls():
    stories = cluster_stories(
        [
            _item("Introducing the Model Context Protocol", "https://anthropic.com/news/mcp"),
            _item("Introducing the Model Context Protocol", "https://news.ycombinator.com/item?id=1"),
        ]
    )
    assert len(stories) == 1
    assert len(stories[0].items) == 2


def test_cluster_stories_keeps_unrelated_titles_apart():
    stories = cluster_stories(
        [
            _item("LangGraph 1.0", "https://blog.langchain.dev/langgraph-1"),
            _item("Computer use in Claude", "https://anthropic.com/news/computer-use"),
        ]
    )
    assert {story.title for story in stories} == {
        "LangGraph 1.0",
        "Computer use in Claude",
    }


def test_mark_new_stories_flags_ids_absent_from_yesterday():
    stories = cluster_stories(
        [
            _item("Old protocol", "https://example.com/old"),
            _item("New agent runtime", "https://example.com/new"),
        ]
    )
    yesterday = {stories[0].id}
    marked = mark_new_stories(stories, yesterday)
    assert [story.title for story in marked if story.is_new] == ["New agent runtime"]
    assert [story.title for story in marked if not story.is_new] == ["Old protocol"]
