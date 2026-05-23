> songshu is a fork of [hermes-agent](https://github.com/NousResearch/hermes-agent). The upstream baseline is recorded in [UPSTREAM.md](./UPSTREAM.md); the current project outline is [docs/development/songshu-立项大纲.md](./docs/development/songshu-立项大纲.md).

# songshu

songshu (Chinese name: 松鼠) is an always-on LLM agent platform for Linux/WSL/VPS deployments, and a ZhenGuo.ai product. It starts from the upstream hermes-agent baseline recorded in [UPSTREAM.md](./UPSTREAM.md), then narrows the surface area around the features this fork actually needs: messaging gateway, browser dashboard, OpenAI-compatible API server, selected model providers, selected skills, and response-latency work.

The current repository has completed the core Z-series reduction work and is now adding the single-host deployment shape.

## Current Scope

- Python package: `songshu_cli`
- Primary CLI: `songshu`
- Data directory: `~/.songshu`
- Dashboard frontend: `web/`
- Upstream release notes, public website, GitHub templates, and Docker install artifacts are removed in this fork

## Development Setup

```bash
cd /home/asfos/songshu
uv sync
cd web && npm install && cd ..
```

Useful commands:

```bash
uv run songshu --version
uv run songshu dashboard --port 9119
uv run songshu dashboard install
uv run songshu gateway run
uv run songshu gateway install
uv run pytest
```

The repository also includes `setup-songshu.sh` for local editable installs:

```bash
./setup-songshu.sh
./songshu --version
```

## Install URL

```text
https://github.com/asfovan/songshu.git
```

## Documentation

The old public Docusaurus site was removed from this fork. Deployment notes live in [docs/deploy.md](./docs/deploy.md), current development notes live under [docs/development/](./docs/development/), and repository-level rules live in [AGENTS.md](./AGENTS.md).

## License

MIT, following the upstream hermes-agent baseline. See [LICENSE](./LICENSE).
