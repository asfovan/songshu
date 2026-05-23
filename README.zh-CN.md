> Songshu 是 [hermes-agent](https://github.com/NousResearch/hermes-agent) 的 fork。上游基线记录在 [UPSTREAM.md](./UPSTREAM.md)，当前长期开发大纲见 [docs/development/songshu-立项大纲.md](./docs/development/songshu-立项大纲.md)。

# Songshu

Songshu（中文名：松鼠）是榛果 / ZhenGuo.ai 旗下、面向 Linux / WSL / VPS 的 always-on LLM agent 平台。当前基于 [UPSTREAM.md](./UPSTREAM.md) 记录的 upstream hermes-agent baseline 做减法和响应优化，保留消息网关、浏览器 dashboard、OpenAI 兼容 API server、精选模型 provider、精选 skills 等核心能力。

当前仓库已完成 Z 系列核心减法与优化，正在补齐单机部署形态。

## 当前范围

- Python 包：`songshu_cli`
- 主 CLI：`songshu`
- 数据目录：`~/.songshu`
- Dashboard 前端：`web/`
- 已删除上游 release notes、公开 website、GitHub 模板/CI、Docker 安装产物

## 开发环境

```bash
cd /home/asfos/songshu
uv sync
cd web && npm install && cd ..
```

常用命令：

```bash
uv run songshu --version
uv run songshu dashboard --port 9119
uv run songshu dashboard install
uv run songshu gateway run
uv run songshu gateway install
uv run pytest
```

本地 editable 安装可用：

```bash
./setup-songshu.sh
./songshu --version
```

## 安装 URL

```text
https://github.com/asfovan/songshu.git
```

## 文档

上游公开 Docusaurus 文档站已从本 fork 删除。部署说明见 [docs/deploy.md](./docs/deploy.md)，当前开发笔记放在 [docs/development/](./docs/development/)，仓库级规则放在 [AGENTS.md](./AGENTS.md)。

## 许可证

MIT，沿用 upstream hermes-agent 基线。详见 [LICENSE](./LICENSE)。
