from datetime import datetime, timedelta, timezone

from agent_frontier.models import Item
from agent_frontier.normalize import recent_items


def test_recent_items_keeps_undated_and_last_36_hours():
    now = datetime(2026, 12, 11, 8, 0, tzinfo=timezone.utc)
    items = [
        Item("fresh", "https://e.com/1", "s", "s", published_at=now - timedelta(hours=12)),
        Item("old", "https://e.com/2", "s", "s", published_at=now - timedelta(hours=40)),
        Item("undated", "https://e.com/3", "s", "s", published_at=None),
    ]
    kept = recent_items(items, now=now, hours=36)
    assert [item.title for item in kept] == ["fresh", "undated"]
