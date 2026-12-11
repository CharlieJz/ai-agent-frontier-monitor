from datetime import datetime, timezone

from agent_frontier.models import Item, Story
from agent_frontier.render import render_home


def test_render_home_puts_new_stories_first_and_lists_failures():
    stories = [
        Story(
            id="new",
            title="New agent runtime",
            canonical_url="https://example.com/new",
            topic="框架",
            is_new=True,
            score=0.9,
            items=[
                Item(
                    title="New agent runtime",
                    url="https://example.com/new",
                    source_id="lab",
                    source_name="Lab Blog",
                )
            ],
        ),
        Story(
            id="old",
            title="Yesterday protocol note",
            canonical_url="https://example.com/old",
            topic="协议与工具",
            is_new=False,
            score=0.8,
            items=[
                Item(
                    title="Yesterday protocol note",
                    url="https://example.com/old",
                    source_id="lab",
                    source_name="Lab Blog",
                )
            ],
        ),
    ]
    html = render_home(
        stories,
        generated_at=datetime(2026, 12, 11, 8, 0, tzinfo=timezone.utc),
        errors=["arxiv rss 502"],
    )
    new_at = html.index("New agent runtime")
    old_at = html.index("Yesterday protocol note")
    assert new_at < old_at
    assert "相对昨天的新变化" in html
    assert "https://example.com/new" in html
    assert "Lab Blog" in html
    assert "arxiv rss 502" in html
    assert "2026-12-11 08:00 UTC" in html
    assert "AI Agent 前沿动态" in html
