from agent_frontier.discover import (
    extract_feed_links,
    extract_unknown_homepages,
    should_promote,
    should_reject,
)


def test_extract_feed_links_resolves_relative_rss_and_atom():
    html = """
    <html><head>
      <link rel="alternate" type="application/rss+xml" href="/feed.xml" title="Blog">
      <link rel="alternate" type="application/atom+xml" href="https://news.example.com/atom.xml">
      <link rel="stylesheet" href="/style.css">
    </head></html>
    """
    links = extract_feed_links(html, "https://blog.example.com/posts/hello")
    assert links == [
        "https://blog.example.com/feed.xml",
        "https://news.example.com/atom.xml",
    ]


def test_extract_unknown_homepages_skips_seed_hosts_and_non_http():
    html = """
    <a href="https://openai.com/blog/agents">known</a>
    <a href="https://www.newlab.dev/research/mcp">new</a>
    <a href="mailto:hi@example.com">mail</a>
    <a href="/about">relative</a>
    """
    found = extract_unknown_homepages(
        html,
        base_url="https://simonwillison.net/2026/dec/1/",
        known_hosts={"openai.com", "simonwillison.net"},
    )
    assert found == ["https://newlab.dev"]


def test_promote_probation_source_after_enough_relevant_days():
    assert should_promote(days_observed=3, relevant_ratio=0.25, fetch_success_ratio=0.9) is True
    assert should_promote(days_observed=2, relevant_ratio=0.9, fetch_success_ratio=1.0) is False
    assert should_promote(days_observed=10, relevant_ratio=0.1, fetch_success_ratio=1.0) is False


def test_reject_probation_source_when_almost_never_relevant():
    assert should_reject(days_observed=7, relevant_ratio=0.01) is True
    assert should_reject(days_observed=7, relevant_ratio=0.2) is False
    assert should_reject(days_observed=3, relevant_ratio=0.0) is False
