# AI Agent 前沿动态持续监控 Agent

每天自动拉取 RSS、发现新信源、把同一件事收成一条，然后发布成一个固定公网网页。

第一版用 LangGraph 编排这些节点：`load → discover → fetch → normalize → cluster → score → render → persist`。

## 本地运行

需要 Python 3.12+。

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -e ".[dev]"
python -m agent_frontier run
```

跑完后打开 `site/index.html`。状态写在 `data/state.json`，下一天用它判断「相对昨天的新变化」。

```bash
pytest
```

## 发布公网链接

1. 把这个仓库推到 GitHub。
2. 仓库 Settings → Pages → Source 选 GitHub Actions。
3. 手动跑一次 Actions 里的 `daily-monitor`。
4. 页面地址是 `https://<用户名>.github.io/<仓库名>/`。

定时任务是每天 08:00（北京时间）。电脑不用开着。

## 你需要配置的

第一版可以零配置跑起来：没有数据库服务器，也暂时不调用模型。

| 项 | 是否必须 | 怎么配 |
|---|---|---|
| Python 3.12+ | 本地跑必须 | 本机安装 |
| GitHub Pages | 要公网链接时必须 | 仓库 Settings → Pages → GitHub Actions |
| `OPENAI_API_KEY` | 第一版不需要 | 第二版做模型审核时再放到 `.env` 或 Actions secrets |
| `OPENAI_BASE_URL` | 否 | 兼容接口时用，例如代理或 DeepSeek |
| `OPENAI_MODEL` | 否 | 第二版默认 `gpt-4.1-mini` |
| 数据库 | 不需要 | 状态是本地 `data/state.json` |

种子信源在 `sources.yaml`。新站点由 Agent 从页面 RSS 和外链自动发现，先进入观察池，不会一上来就进首页。
