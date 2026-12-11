from __future__ import annotations

from datetime import datetime
from html import escape

from agent_frontier.models import Story

_TOPIC_ORDER = ("协议与工具", "模型能力", "框架", "论文", "工程实践")


def render_home(
    stories: list[Story],
    generated_at: datetime,
    errors: list[str] | None = None,
) -> str:
    errors = errors or []
    new_stories = [story for story in stories if story.is_new]
    ordered = [*new_stories, *[story for story in stories if not story.is_new]]
    generated = generated_at.strftime("%Y-%m-%d %H:%M UTC")

    parts = [
        "<!DOCTYPE html>",
        '<html lang="zh-CN">',
        "<head>",
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        "<title>AI Agent 前沿动态</title>",
        "<style>",
        "body{font-family:sans-serif;max-width:52rem;margin:2rem auto;padding:0 1rem;line-height:1.5;color:#111}",
        "h1,h2{font-weight:600}",
        "article{border-top:1px solid #ddd;padding:1rem 0}",
        ".meta{color:#555;font-size:0.9rem}",
        ".new{color:#0b6}",
        ".fail{color:#b00}",
        "a{color:#06c}",
        "</style>",
        "</head>",
        "<body>",
        "<h1>AI Agent 前沿动态</h1>",
        f'<p class="meta">上次运行 {escape(generated)}</p>',
        "<h2>相对昨天的新变化</h2>",
    ]
    if new_stories:
        parts.append(f"<p>今天新增 {len(new_stories)} 条，相对昨天尚未出现过。</p>")
        parts.extend(_story_html(story) for story in new_stories)
    else:
        parts.append("<p>今天没有相对昨天的新增条目。</p>")

    parts.append("<h2>今日条目</h2>")
    if not ordered:
        parts.append("<p>今天没有通过筛选的条目。</p>")
    else:
        for topic in _TOPIC_ORDER:
            grouped = [story for story in ordered if story.topic == topic]
            if not grouped:
                continue
            parts.append(f"<h3>{escape(topic)}</h3>")
            parts.extend(_story_html(story) for story in grouped)

    parts.append("<h2>信源状态</h2>")
    if errors:
        parts.append('<ul class="fail">')
        parts.extend(f"<li>{escape(error)}</li>" for error in errors)
        parts.append("</ul>")
    else:
        parts.append("<p>全部信源拉取成功。</p>")
    parts.extend(["</body>", "</html>"])
    return "\n".join(parts)


def _story_html(story: Story) -> str:
    sources = "、".join(dict.fromkeys(item.source_name for item in story.items))
    badge = '<span class="new">新</span> ' if story.is_new else ""
    extras = ""
    if len(story.items) > 1:
        extras = f'<p class="meta">同时见于 {len(story.items)} 个来源</p>'
    return (
        "<article>"
        f"<h4>{badge}<a href=\"{escape(story.canonical_url, quote=True)}\">{escape(story.title)}</a></h4>"
        f'<p class="meta">{escape(sources)} · {escape(story.topic)}</p>'
        f"{extras}"
        "</article>"
    )
