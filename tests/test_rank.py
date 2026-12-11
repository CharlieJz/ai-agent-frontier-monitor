from agent_frontier.models import Item, Story
from agent_frontier.rank import select_for_page


def _story(title: str, score: float, is_new: bool, source_id: str = "s") -> Story:
    return Story(
        id=title,
        title=title,
        canonical_url=f"https://example.com/{title}",
        is_new=is_new,
        score=score,
        items=[
            Item(
                title=title,
                url=f"https://example.com/{title}",
                source_id=source_id,
                source_name=source_id,
            )
        ],
    )


def test_select_for_page_keeps_new_high_score_stories_within_limit():
    stories = [
        _story("old-high", 0.99, False),
        _story("new-low", 0.51, True),
        _story("new-high", 0.9, True),
        *[_story(f"extra-{i}", 0.8, True) for i in range(40)],
    ]
    selected = select_for_page(stories, limit=30, max_per_source=30)
    titles = [story.title for story in selected]
    assert len(selected) == 30
    assert selected[0].title == "new-high"
    assert all(story.is_new for story in selected)
    assert "old-high" not in titles
    assert "new-low" not in titles


def test_select_for_page_caps_one_source_so_blogs_still_appear():
    arxiv = [_story(f"arxiv-{i:02d}", 0.95, True, "arxiv") for i in range(20)]
    blog = [_story("OpenAI agents SDK", 0.7, True, "openai")]
    selected = select_for_page(arxiv + blog, limit=10, max_per_source=6)
    sources = [story.items[0].source_id for story in selected]
    assert sources.count("arxiv") == 6
    assert "openai" in sources
    assert len(selected) == 7
