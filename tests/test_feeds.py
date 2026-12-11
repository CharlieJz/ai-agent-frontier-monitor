from datetime import datetime, timezone

from agent_frontier.feeds import parse_feed
from agent_frontier.models import Source

RSS = """<?xml version="1.0"?>
<rss version="2.0">
  <channel>
    <title>Lab Blog</title>
    <item>
      <title>Introducing MCP</title>
      <link>https://lab.example/mcp?utm_source=rss</link>
      <guid>mcp-1</guid>
      <pubDate>Wed, 10 Dec 2026 08:00:00 GMT</pubDate>
      <description>A protocol for agent tool use.</description>
    </item>
    <item>
      <title>Office holiday hours</title>
      <link>https://lab.example/holiday</link>
      <guid>holiday-1</guid>
      <pubDate>Tue, 09 Dec 2026 08:00:00 GMT</pubDate>
    </item>
  </channel>
</rss>
"""

ATOM = """<?xml version="1.0"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <title>Atom Lab</title>
  <entry>
    <title>Computer use demo</title>
    <id>atom-1</id>
    <link href="https://atom.example/computer-use"/>
    <updated>2026-12-10T09:00:00Z</updated>
    <summary>Agents using a desktop.</summary>
  </entry>
</feed>
"""


def test_parse_rss_items_keep_guid_link_and_timestamp():
    source = Source(id="lab", name="Lab", url="https://lab.example/rss.xml")
    items = parse_feed(RSS, source)
    assert [item.title for item in items] == ["Introducing MCP", "Office holiday hours"]
    assert items[0].guid == "mcp-1"
    assert items[0].url == "https://lab.example/mcp?utm_source=rss"
    assert items[0].published_at == datetime(2026, 12, 10, 8, 0, tzinfo=timezone.utc)
    assert "protocol" in items[0].summary.lower()
    assert items[0].source_id == "lab"


def test_parse_atom_items():
    source = Source(id="atom", name="Atom Lab", url="https://atom.example/atom.xml")
    items = parse_feed(ATOM, source)
    assert len(items) == 1
    assert items[0].title == "Computer use demo"
    assert items[0].url == "https://atom.example/computer-use"
    assert items[0].guid == "atom-1"
    assert items[0].published_at == datetime(2026, 12, 10, 9, 0, tzinfo=timezone.utc)
