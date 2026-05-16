> zhenguo is a fork of [hermes-agent](https://github.com/NousResearch/hermes-agent). The upstream baseline is recorded in [UPSTREAM.md](./UPSTREAM.md); the current project outline is [docs/development/zhenguo-立项大纲.md](./docs/development/zhenguo-立项大纲.md).

# zhenguo

zhenguo is an always-on LLM agent platform for Linux/WSL/VPS deployments. It starts from the hermes-agent codebase, then narrows the surface area around the features this fork actually needs: messaging gateway, browser dashboard, OpenAI-compatible API server, selected model providers, selected skills, and response-latency work.

The current repository is in Phase Z1: global rebrand from `hermes` to `zhenguo`, with backward-compatible legacy entry points where they are still needed.

## Current Scope

- Python package: `zhenguo_cli`
- Primary CLI: `zhenguo`
- Legacy CLI aliases: `hermes`, `hermes-agent`, `hermes-acp`
- Data directory: `~/.zhenguo`
- Legacy data compatibility: `~/.hermes` and `HERMES_*` remain readable during migration
- Dashboard frontend: `web/`
- Upstream release notes, public website, GitHub templates, and Docker install artifacts are removed in this fork

## Development Setup

```bash
cd /home/asfos/zhenguo
uv sync
cd web && npm install && cd ..
```

Useful commands:

```bash
uv run zhenguo --version
uv run zhenguo dashboard --port 9119
uv run zhenguo gateway run
uv run pytest
```

The repository also includes `setup-zhenguo.sh` for local editable installs:

```bash
./setup-zhenguo.sh
./zhenguo --version
```

## Install URL Placeholder

The public origin has not been finalized in Phase Z1. Installer URLs currently use:

```text
https://github.com/<your-org>/zhenguo.git
```

TODO(Z8): replace this placeholder with the real origin URL when deployment packaging is finalized.

## Compatibility Notes

Existing `hermes` command names and `hermes_cli` imports are kept as compatibility shims during the rename phase. New code should use `zhenguo`, `zhenguo-agent`, `zhenguo-acp`, and `zhenguo_cli`.

`ZHENGUO_*` environment variables are preferred. `HERMES_*` variables remain fallback-compatible so existing local configuration can keep working while `~/.hermes` is migrated to `~/.zhenguo`.

## Documentation

The old public Docusaurus site was removed from this fork. Current development notes live under [docs/development/](./docs/development/), and repository-level rules live in [AGENTS.md](./AGENTS.md).

## License

MIT, following the upstream hermes-agent baseline. See [LICENSE](./LICENSE).
