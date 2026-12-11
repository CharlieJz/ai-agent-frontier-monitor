from agent_frontier.normalize import canonical_url, dedup_items, item_identity
from agent_frontier.models import Item


def test_canonical_url_strips_tracking_query_and_fragment():
    url = "https://Blog.Example.com/posts/mcp/?utm_source=twitter&utm_medium=social#section"
    assert canonical_url(url) == "https://blog.example.com/posts/mcp"


def test_canonical_url_treats_www_and_trailing_slash_as_same_page():
    assert canonical_url("https://www.example.com/feed/") == canonical_url(
        "https://example.com/feed"
    )


def test_item_identity_prefers_guid_over_url():
    assert (
        item_identity("guid-1", "https://example.com/a?utm_source=x") == "guid-1"
    )


def test_item_identity_falls_back_to_canonical_url():
    assert item_identity("  ", "https://WWW.Example.com/a/") == "https://example.com/a"


def test_dedup_items_keeps_first_when_guid_or_canonical_url_match():
    items = [
        Item(
            title="First",
            url="https://example.com/mcp?utm_source=a",
            source_id="openai",
            source_name="OpenAI",
            guid="mcp-1",
        ),
        Item(
            title="Duplicate guid",
            url="https://other.example/copy",
            source_id="hn",
            source_name="HN",
            guid="mcp-1",
        ),
        Item(
            title="Same page tracking params",
            url="https://www.example.com/other/",
            source_id="blog",
            source_name="Blog",
        ),
        Item(
            title="Same page clean",
            url="https://example.com/other?utm_campaign=x",
            source_id="blog",
            source_name="Blog",
        ),
        Item(
            title="Distinct",
            url="https://example.com/new-protocol",
            source_id="blog",
            source_name="Blog",
        ),
    ]

    kept = dedup_items(items)

    assert [item.title for item in kept] == [
        "First",
        "Same page tracking params",
        "Distinct",
    ]
