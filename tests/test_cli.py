from pathlib import Path

from agent_frontier.cli import main
from agent_frontier.models import FetchResult

from test_graph import FRESH_HOME, FRESH_RSS, LAB_HOME, LAB_RSS, NOW, SEED_YAML


class MapFetcher:
    def __init__(self, pages: dict[str, str]) -> None:
        self.pages = pages

    def get(self, url: str) -> FetchResult:
        if url not in self.pages:
            return FetchResult(url=url, status=502, text="", error="502 from test")
        return FetchResult(url=url, status=200, text=self.pages[url])


def test_cli_run_writes_public_index(tmp_path: Path) -> None:
    sources = tmp_path / "sources.yaml"
    sources.write_text(SEED_YAML, encoding="utf-8")
    site = tmp_path / "site"
    fetcher = MapFetcher(
        {
            "https://lab.example/": LAB_HOME,
            "https://lab.example/rss.xml": LAB_RSS,
            "https://fresh.example": FRESH_HOME,
            "https://fresh.example/": FRESH_HOME,
            "https://fresh.example/feed.xml": FRESH_RSS,
        }
    )
    code = main(
        [
            "run",
            "--sources",
            str(sources),
            "--data-dir",
            str(tmp_path / "data"),
            "--site-dir",
            str(site),
        ],
        fetcher=fetcher,
        now=NOW,
    )

    assert code == 0
    html = (site / "index.html").read_text(encoding="utf-8")
    assert "Introducing MCP for agents" in html
    assert (tmp_path / "data" / "state.json").exists()
