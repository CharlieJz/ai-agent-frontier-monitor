from __future__ import annotations

from agent_frontier.models import Item, Source, Story

_KEYWORDS = (
    "multi-agent",
    "multi agent",
    "computer use",
    "computer-use",
    "tool use",
    "tool-use",
    "function calling",
    "claude code",
    "langgraph",
    "langchain",
    "autogen",
    "crewai",
    "mcp",
    "subagent",
    "orchestrat",
    "agentic",
    "agent",
)


def _blob(title: str, summary: str) -> str:
    return f"{title}\n{summary}".lower()


def relevance_score(title: str, summary: str, source_tier: str) -> float:
    text = _blob(title, summary)
    hits = sum(1 for keyword in _KEYWORDS if keyword in text)
    score = min(1.0, hits * 0.3)
    if source_tier == "seed" and hits:
        score = min(1.0, score + 0.4)
    return score


def decide_route(score: float) -> str:
    return "select" if score >= 0.5 else "drop"


def assign_topic(title: str) -> str:
    lowered = title.lower()
    if "arxiv" in lowered:
        return "论文"
    if any(token in lowered for token in ("langgraph", "langchain", "autogen", "crewai", "semantic kernel")):
        return "框架"
    if any(token in lowered for token in ("mcp", "protocol", "model context")):
        return "协议与工具"
    if any(token in lowered for token in ("gpt", "claude", "gemini", "computer use", "computer-use")):
        return "模型能力"
    return "工程实践"


def score_stories(stories: list[Story], sources: dict[str, Source]) -> list[Story]:
    kept: list[Story] = []
    for story in stories:
        best = 0.0
        for item in story.items:
            source = sources.get(item.source_id)
            tier = source.tier if source else "discovered"
            best = max(best, relevance_score(item.title, item.summary, tier))
        story.score = best
        story.topic = assign_topic(story.title)
        if decide_route(best) == "select":
            kept.append(story)
    kept.sort(key=lambda story: story.score, reverse=True)
    return kept
