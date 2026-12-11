from __future__ import annotations

import argparse
import os
from datetime import datetime, timezone
from pathlib import Path

os.environ.setdefault("LANGCHAIN_TRACING_V2", "false")
os.environ.setdefault("LANGSMITH_TRACING", "false")

from agent_frontier.fetch import Fetcher, HttpxFetcher
from agent_frontier.graph import run_monitor

ROOT = Path(__file__).resolve().parents[2]


def main(
    argv: list[str] | None = None,
    *,
    fetcher: Fetcher | None = None,
    now: datetime | None = None,
) -> int:
    parser = argparse.ArgumentParser(description="AI Agent 前沿动态持续监控 Agent")
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="Fetch sources, score stories, publish the public page")
    run.add_argument("--sources", type=Path, default=ROOT / "sources.yaml")
    run.add_argument("--data-dir", type=Path, default=Path(os.environ.get("AGENT_FRONTIER_DATA_DIR", ROOT / "data")))
    run.add_argument("--site-dir", type=Path, default=Path(os.environ.get("AGENT_FRONTIER_SITE_DIR", ROOT / "site")))
    args = parser.parse_args(argv)

    if args.command == "run":
        data_dir: Path = args.data_dir
        data_dir.mkdir(parents=True, exist_ok=True)
        result = run_monitor(
            sources_path=args.sources,
            state_path=data_dir / "state.json",
            site_dir=args.site_dir,
            fetcher=fetcher or HttpxFetcher(),
            now=now or datetime.now(timezone.utc),
        )
        print(f"published {len(result.selected_titles)} stories to {args.site_dir / 'index.html'}")
        if result.errors:
            print(f"{len(result.errors)} source errors")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
