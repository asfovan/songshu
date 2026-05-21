---
name: songshu-agent
description: "Use when configuring, operating, debugging, or extending songshu itself: CLI, gateway, dashboard, model providers, tools, skills, API server, profiles, memory, cron, or deployment."
version: 1.0.0
author: songshu
license: MIT
platforms: [linux, macos, windows]
metadata:
  songshu:
    tags: [songshu, setup, configuration, cli, gateway, dashboard, skills, providers, development]
    homepage: https://github.com/asfovan/songshu
    related_skills: [claude-code, codex, opencode]
---

# songshu Agent

## Overview

songshu is an always-on LLM agent platform for Linux, WSL, VPS, and browser/mobile administration. It started from an upstream agent baseline, but the active product surface is deliberately smaller: fewer messaging adapters, fewer provider paths, opt-in skills, a renamed data directory, and latency work focused on first-token response time.

Use this skill as the current reference when a user asks about songshu itself. Do not assume upstream commands, directories, providers, adapters, or docs still apply unless the local code confirms them.

Repository: https://github.com/asfovan/songshu

## Current Scope

Primary entry points:

```bash
songshu
songshu chat
songshu gateway run
songshu dashboard --port 9119
songshu --version
```

Core paths:

- Package and CLI modules live in `songshu_cli/`.
- The web dashboard lives in `web/`.
- User data lives under `~/.songshu/`.
- `SONGSHU_HOME` is the supported override for the data directory.
- Legacy upstream home env var and dot-dir fallback behavior has been removed.

Supported messaging and gateway surfaces after the reduction phases:

- Telegram
- Feishu
- WeCom / enterprise WeChat
- WeCom callback
- Webhook
- Email
- OpenAI-compatible API server

Supported model provider families after provider pruning:

- OpenAI
- Anthropic
- Gemini
- DeepSeek
- Qwen
- GLM
- Custom OpenAI-compatible endpoints

Skills are opt-in by default. The always-on kernel skill is `songshu-agent`; other shipped skills are only injected when explicitly enabled or requested.

## Operating songshu

### Setup and Health

Use `uv` for Python dependencies and `npm` inside `web/` for the dashboard:

```bash
cd /home/asfos/songshu
uv sync
cd web
npm install
cd ..
```

Useful smoke checks:

```bash
uv run songshu --version
uv run python -c "from agent.skill_utils import ALWAYS_ON_SKILLS; print(ALWAYS_ON_SKILLS)"
uv run songshu dashboard --port 9119
uv run songshu gateway run
```

For a dashboard smoke, start `songshu dashboard --port 9119` and request `http://127.0.0.1:9119/api/status`.

### Configuration

Important commands:

```bash
songshu setup
songshu model
songshu config
songshu config edit
songshu config set KEY VALUE
songshu config env-path
songshu doctor
```

Configuration is stored in `~/.songshu/config.yaml`; secrets and environment overrides are stored in `~/.songshu/.env`.

When debugging configuration, prefer the code in `songshu_cli/config.py`, `songshu_cli/model_switch.py`, and `songshu_constants.py` over upstream documentation. The project is mid-fork and docs URLs may still be placeholders until deployment docs are published.

### Gateway

Common commands:

```bash
songshu gateway setup
songshu gateway run
songshu gateway status
songshu gateway restart
```

The gateway is intended to run continuously and receive messages from the supported platforms listed above. Platform-specific behavior should be checked in the local adapter modules and tests because unsupported upstream adapters were removed.

### Dashboard

The dashboard is a React/Vite frontend served by the Python web server. It is the preferred admin UI for local browser, mobile browser, and remote VPS workflows.

```bash
songshu dashboard --host 127.0.0.1 --port 9119
```

For remote access, deployment hardening belongs to the Z8 deployment phase. Do not invent ad hoc public exposure guidance without checking the current deployment docs or code.

## Skills

songshu keeps the Anthropic-style `SKILL.md` convention with YAML frontmatter. Shipped skills live under `skills/`.

Behavioral rules:

- `songshu-agent` is always on and cannot be disabled.
- Other skills are opt-in and must be explicitly enabled or requested.
- When adding an in-repo skill, place it under `skills/<category>/<skill-name>/SKILL.md`.
- Keep frontmatter names lowercase with hyphens.
- Use `metadata.songshu` for songshu-owned metadata in new or renamed skills.

Useful commands:

```bash
songshu skills list
songshu skills search QUERY
songshu skills install ID
songshu skills inspect ID
songshu skills config
songshu skills update
```

## Development Notes

The active development outline is `docs/development/songshu-立项大纲.md`. Treat it as a project plan snapshot, not as a replacement for code inspection.

Phase status relevant to this skill:

- Z2 reduced IM adapters from the broad upstream set to the supported songshu surfaces.
- Z3 reduced provider support to the selected families listed above.
- Z4 made skills opt-in by default.
- Z5 improved first-token latency; recorded benchmark wins include custom `gpt-5.5` p50 first token down 52.0 percent and `deepseek-chat` down 39.7 percent in the documented warm real-conversation scenarios.
- H2 made `~/.songshu/` the only default data directory and removed legacy upstream home fallback behavior.
- H3 renamed root upstream-prefixed modules to `songshu_*.py`.
- H4 renamed this always-on kernel skill to `songshu-agent`.

Testing convention for phase-level validation is the two-step pytest method described in the project outline. For focused edits, run the smallest relevant sub-suite first, then run the phase validation commands before declaring the phase complete.

## Common Pitfalls

1. Do not reuse upstream CLI examples for songshu workflows. Use `songshu`.

2. Do not write new guidance that points users to the upstream dot-dir. Use `~/.songshu`.

3. Do not assume every upstream provider or IM adapter still exists. Check local modules and config schema before answering.

4. Do not enable all skills by default. songshu's current behavior is opt-in except for `songshu-agent`.

5. Do not rely on upstream public docs as authoritative for this fork. Use the local code, README, and current development notes; treat upstream docs links as placeholders until songshu deployment docs exist.

## Quick Reference

| Need | Start Here |
| --- | --- |
| CLI entrypoint | `songshu --help` |
| Config | `songshu config`, `songshu_cli/config.py` |
| Provider/model selection | `songshu model`, `songshu_cli/model_switch.py` |
| Gateway | `songshu gateway --help`, `gateway/`, `songshu_cli/gateway.py` |
| Dashboard | `songshu dashboard --port 9119`, `web/`, `songshu_cli/web_server.py` |
| Skills | `songshu skills --help`, `agent/skill_utils.py`, `tools/skills_tool.py` |
| Data directory | `~/.songshu/`, `SONGSHU_HOME`, `songshu_constants.py` |
| Project status | `docs/development/songshu-立项大纲.md` |
