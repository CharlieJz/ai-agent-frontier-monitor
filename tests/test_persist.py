from datetime import datetime, timezone
from pathlib import Path

from agent_frontier.models import Source, Story
from agent_frontier.persist import load_state, save_state


def test_save_and_load_round_trip_sources_and_yesterday_ids(tmp_path: Path):
    path = tmp_path / "state.json"
    sources = [
        Source(
            id="openai",
            name="OpenAI",
            url="https://openai.com/blog/rss.xml",
            homepage="https://openai.com/blog",
            tier="seed",
            status="seed",
        ),
        Source(
            id="newlab",
            name="newlab.dev",
            url="https://newlab.dev/feed.xml",
            homepage="https://newlab.dev",
            tier="discovered",
            status="probation",
            days_observed=1,
        ),
    ]
    save_state(
        path,
        sources=sources,
        yesterday_story_ids=["https://example.com/old"],
        seen_item_keys=["guid-1"],
        last_run_at=datetime(2026, 12, 10, 8, 0, tzinfo=timezone.utc),
        errors=["hnrss timed out"],
    )

    loaded = load_state(path)
    assert [source.id for source in loaded.sources] == ["openai", "newlab"]
    assert loaded.sources[1].status == "probation"
    assert loaded.yesterday_story_ids == ["https://example.com/old"]
    assert loaded.seen_item_keys == ["guid-1"]
    assert loaded.last_run_at == datetime(2026, 12, 10, 8, 0, tzinfo=timezone.utc)
    assert loaded.errors == ["hnrss timed out"]


def test_load_state_missing_file_returns_empty(tmp_path: Path):
    loaded = load_state(tmp_path / "missing.json")
    assert loaded.sources == []
    assert loaded.yesterday_story_ids == []
    assert loaded.seen_item_keys == []
    assert loaded.last_run_at is None
