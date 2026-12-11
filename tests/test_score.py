from agent_frontier.models import Item, Source, Story
from agent_frontier.score import assign_topic, decide_route, relevance_score, score_stories


def test_seed_source_about_agents_is_selected():
    score = relevance_score(
        title="A new computer-use agent",
        summary="Claude can use a computer.",
        source_tier="seed",
    )
    assert score >= 0.5
    assert decide_route(score) == "select"


def test_generic_ai_news_from_discovered_source_is_dropped():
    score = relevance_score(
        title="GPU prices rise again",
        summary="Hardware market update for data centers.",
        source_tier="discovered",
    )
    assert score < 0.5
    assert decide_route(score) == "drop"


def test_mcp_and_multi_agent_keywords_are_enough_without_seed_boost():
    score = relevance_score(
        title="MCP servers for multi-agent tool use",
        summary="",
        source_tier="discovered",
    )
    assert decide_route(score) == "select"


def test_assign_topic_uses_title_cues():
    assert assign_topic("Announcing Model Context Protocol") == "协议与工具"
    assert assign_topic("GPT-5 agent improvements") == "模型能力"
    assert assign_topic("LangGraph 1.0 release") == "框架"
    assert assign_topic("arXiv: Multi-agent debate") == "论文"
    assert assign_topic("How we debug tool calling") == "工程实践"


def test_score_stories_drops_low_relevance_and_keeps_max_item_score():
    kept = score_stories(
        [
            Story(
                id="1",
                title="MCP launch",
                canonical_url="https://example.com/mcp",
                items=[
                    Item(
                        title="MCP launch",
                        url="https://example.com/mcp",
                        source_id="openai",
                        source_name="OpenAI",
                    )
                ],
            ),
            Story(
                id="2",
                title="GPU prices",
                canonical_url="https://example.com/gpu",
                items=[
                    Item(
                        title="GPU prices",
                        url="https://example.com/gpu",
                        source_id="hn",
                        source_name="HN",
                    )
                ],
            ),
        ],
        sources={
            "openai": Source(id="openai", name="OpenAI", url="https://openai.com/blog/rss.xml", tier="seed", status="seed"),
            "hn": Source(id="hn", name="HN", url="https://hnrss.org/newest", tier="discovered", status="probation"),
        },
    )
    assert [story.title for story in kept] == ["MCP launch"]
    assert kept[0].topic == "协议与工具"
    assert kept[0].score >= 0.5
