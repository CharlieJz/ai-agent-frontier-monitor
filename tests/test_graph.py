from datetime import datetime, timezone
from pathlib import Path

from agent_frontier.graph import run_monitor
from agent_frontier.models import FetchResult
from agent_frontier.persist import load_state

NOW = datetime(2026, 12, 11, 8, 0, tzinfo=timezone.utc)

SEED_YAML = """
sources:
  - id: lab
    name: Lab Blog
    url: https://lab.example/rss.xml
    homepage: https://lab.example/
  - id: down
    name: Down Source
    url: https://down.example/rss.xml
    homepage: https://down.example/
"""

LAB_HOME = """
<html><head>
  <link rel="alternate" type="application/rss+xml" href="/rss.xml">
</head>
<body>
  <a href="https://fresh.example/posts/mcp">related lab</a>
</body></html>
"""

LAB_RSS = """<?xml version="1.0"?>
<rss version="2.0"><channel>
  <item>
    <title>Introducing MCP for agents</title>
    <link>https://lab.example/mcp</link>
    <guid>mcp-1</guid>
    <pubDate>Wed, 10 Dec 2026 20:00:00 GMT</pubDate>
  </item>
  <item>
    <title>GPU prices rise again</title>
    <link>https://lab.example/gpu</link>
    <guid>gpu-1</guid>
    <pubDate>Wed, 10 Dec 2026 21:00:00 GMT</pubDate>
  </item>
  <item>
    <title>Ancient agent paper</title>
    <link>https://lab.example/old</link>
    <guid>old-1</guid>
    <pubDate>Mon, 01 Dec 2026 08:00:00 GMT</pubDate>
  </item>
</channel></rss>
"""

FRESH_HOME = """
<html><head>
  <link rel="alternate" type="application/rss+xml" href="/feed.xml">
</head></html>
"""

FRESH_RSS = """<?xml version="1.0"?>
<rss version="2.0"><channel>
  <item>
    <title>Multi-agent tool use notes</title>
    <link>https://fresh.example/multi-agent</link>
    <guid>fresh-1</guid>
    <pubDate>Thu, 10 Dec 2026 22:00:00 GMT</pubDate>
  </item>
</channel></rss>
"""


class MapFetcher:
    def __init__(self, pages: dict[str, str]) -> None:
        self.pages = pages

    def get(self, url: str) -> FetchResult:
        if url not in self.pages:
            return FetchResult(url=url, status=502, text="", error="502 from test")
        return FetchResult(url=url, status=200, text=self.pages[url])


def _write_sources(tmp_path: Path) -> Path:
    path = tmp_path / "sources.yaml"
    path.write_text(SEED_YAML, encoding="utf-8")
    return path


def test_run_monitor_publishes_new_agent_stories_and_discovers_feeds(tmp_path: Path):
    result = run_monitor(
        sources_path=_write_sources(tmp_path),
        state_path=tmp_path / "state.json",
        site_dir=tmp_path / "site",
        fetcher=MapFetcher(
            {
                "https://lab.example/": LAB_HOME,
                "https://lab.example/rss.xml": LAB_RSS,
                "https://fresh.example": FRESH_HOME,
                "https://fresh.example/": FRESH_HOME,
                "https://fresh.example/feed.xml": FRESH_RSS,
            }
        ),
        now=NOW,
    )

    html = (tmp_path / "site" / "index.html").read_text(encoding="utf-8")
    assert "Introducing MCP for agents" in html
    assert "Multi-agent tool use notes" in html
    assert "GPU prices rise again" not in html
    assert "Ancient agent paper" not in html
    assert "相对昨天的新变化" in html
    assert "502 from test" in html
    assert (tmp_path / "site" / "index.html").exists()

    state = load_state(tmp_path / "state.json")
    discovered = [source for source in state.sources if source.id.startswith("fresh.example")]
    assert discovered
    assert discovered[0].status == "probation"
    assert "https://lab.example/mcp" in state.yesterday_story_ids
    assert result.selected_titles == [
        "Introducing MCP for agents",
        "Multi-agent tool use notes",
    ]


def test_second_run_does_not_mark_same_story_as_new(tmp_path: Path):
    kwargs = dict(
        sources_path=_write_sources(tmp_path),
        state_path=tmp_path / "state.json",
        site_dir=tmp_path / "site",
        fetcher=MapFetcher(
            {
                "https://lab.example/": LAB_HOME,
                "https://lab.example/rss.xml": LAB_RSS,
                "https://fresh.example": FRESH_HOME,
                "https://fresh.example/": FRESH_HOME,
                "https://fresh.example/feed.xml": FRESH_RSS,
            }
        ),
        now=NOW,
    )
    run_monitor(**kwargs)
    run_monitor(**kwargs)
    html = (tmp_path / "site" / "index.html").read_text(encoding="utf-8")
    mcp_block_start = html.index("Introducing MCP for agents")
    window = html[max(0, mcp_block_start - 80) : mcp_block_start]
    assert "新</span>" not in window
    assert "今天没有相对昨天的新增条目" in html


def test_discover_caps_outbound_homepage_probes(tmp_path: Path):
    links = "\n".join(f'<a href="https://site{i}.example/post">x</a>' for i in range(30))
    home = f"<html><head></head><body>{links}</body></html>"
    sources = tmp_path / "sources.yaml"
    sources.write_text(
        """
sources:
  - id: lab
    name: Lab Blog
    url: https://lab.example/rss.xml
    homepage: https://lab.example/
""",
        encoding="utf-8",
    )
    requested: list[str] = []

    class RecordingFetcher:
        def get(self, url: str) -> FetchResult:
            requested.append(url)
            if url == "https://lab.example/":
                return FetchResult(url=url, status=200, text=home)
            if url == "https://lab.example/rss.xml":
                return FetchResult(url=url, status=200, text=LAB_RSS)
            return FetchResult(url=url, status=200, text="<html></html>")

    run_monitor(
        sources_path=sources,
        state_path=tmp_path / "state.json",
        site_dir=tmp_path / "site",
        fetcher=RecordingFetcher(),
        now=NOW,
    )
    outbound = [url for url in requested if "site" in url and url.endswith(".example")]
    assert len(outbound) <= 8
    assert len(outbound) > 0
