# Phase H4 Notes - Skills And Misc Cleanup

Date: 2026-05-18
Branch: `codex/phase-h4-cleanup`
Base commit: `a2b2eb780`

## Scope

H4 closes the H-series rename cleanup outside the H1/H2/H3 core surfaces:

- Rename the always-on kernel skill from `hermes-agent` to `zhenguo-agent`.
- Rewrite the kernel skill content so it matches the current zhenguo product
  surface rather than upstream Hermes.
- Rename remaining H4-owned skill directories and helper modules.
- Rename H4-owned production identifiers such as `hermes_tools_mcp_server`,
  `hermes_xai_user_agent`, `hermes_lsp_bin_dir`, and the CLI user-agent
  constant.
- Clean non-attribution user-facing `Hermes` wording in README, production
  docstrings, and in-repo skills.

Out of scope: `source/`, `optional-skills/`, historical phase docs, benchmark
logs, fork attribution, real Nous Hermes model-family names, and deployment
artifacts that Z8 will decide (`hermes-gateway` unit / `ai.hermes.gateway`
launchd label).

## Changes

- Renamed:
  - `skills/autonomous-ai-agents/hermes-agent/` ->
    `skills/autonomous-ai-agents/zhenguo-agent/`
  - `skills/software-development/hermes-agent-skill-authoring/` ->
    `skills/software-development/zhenguo-agent-skill-authoring/`
  - `skills/software-development/debugging-hermes-tui-commands/` ->
    `skills/software-development/debugging-zhenguo-tui-commands/`
  - `skills/productivity/google-workspace/scripts/_hermes_home.py` ->
    `skills/productivity/google-workspace/scripts/_zhenguo_home.py`
  - `agent/transports/hermes_tools_mcp_server.py` ->
    `agent/transports/zhenguo_tools_mcp_server.py`
  - matching tests under `tests/agent/transports/` and `tests/zhenguo_state/`.
- Rewrote `skills/autonomous-ai-agents/zhenguo-agent/SKILL.md` around:
  - `zhenguo`, `zhenguo gateway run`, and `zhenguo dashboard`.
  - `~/.zhenguo` / `ZHENGUO_HOME` as the only home path.
  - Current retained gateway surfaces: Telegram, Feishu, WeCom, WeCom callback,
    Webhook, Email, and OpenAI-compatible API server.
  - Current provider families: OpenAI, Anthropic, Gemini, DeepSeek, Qwen, GLM,
    and custom OpenAI-compatible endpoints.
  - Z4 opt-in skills and Z5 latency benchmark results.
- Updated always-on anchors:
  - `agent/skill_utils.py` -> `ALWAYS_ON_SKILLS = frozenset({"zhenguo-agent"})`
  - `agent/prompt_builder.py` and `run_agent.py` -> `ZHENGUO_AGENT_HELP_GUIDANCE`
  - `agent/copilot_acp_client.py` -> ACP client identity `zhenguo-agent` /
    `zhenguo`
- Updated H4 identifiers and imports:
  - `hermes_tools_mcp_server` -> `zhenguo_tools_mcp_server`
  - `hermes_xai_user_agent` -> `zhenguo_xai_user_agent`
  - `hermes_lsp_bin_dir` -> `zhenguo_lsp_bin_dir`
  - `_hermes_home` -> `_zhenguo_home`
  - `_HERMES_USER_AGENT` -> `_ZHENGUO_USER_AGENT`
- Cleaned additional production-facing `hermes-agent` strings:
  - API server advertised model/platform now defaults to `zhenguo-agent`.
  - API server extension payloads use `zhenguo` instead of `hermes`.
  - Email IMAP ID identifies as `zhenguo-agent`.
  - Backup/profile infrastructure excludes use the current `zhenguo` repo
    directory name.
  - Windows stdio PATH prefill points at `%LOCALAPPDATA%\\zhenguo\\...`.
  - Detached gateway restart/update now resolves the `zhenguo` binary instead
    of the removed `hermes` command.
- Cleaned README and production/user-facing wording while preserving fork
  attribution and real upstream/model names.
- Kept upstream docs URLs where no zhenguo docs site exists yet, and added
  `TODO(Z8)` comments above the touched constants.
- `docs/hermes-local-setup.md` does not exist in the current tree, so no file
  deletion was needed.

## Mechanical Checks

Directory and file checks:

```text
ls skills/autonomous-ai-agents/ | grep hermes
find skills/ -iname '*hermes*' -not -path '*/optional-skills/*'
find skills/ -name '_hermes_home*' -not -path '*/optional-skills/*'
find . -name 'hermes_tools_mcp_server*' -not -path './source/*' -not -path './.git/*'
```

Result: no lines.

Identifier grep:

```text
rg -n '\bhermes_(xai_user_agent|lsp_bin_dir|tools_mcp_server)\b' \
  --glob '*.py' --glob '!source/**' --glob '!optional-skills/**'
```

Result: no lines.

Always-on skill smoke:

```text
uv run python -c "from agent.skill_utils import ALWAYS_ON_SKILLS; print(ALWAYS_ON_SKILLS)"
```

Result:

```text
frozenset({'zhenguo-agent'})
```

Changed Python files:

```text
git diff --name-only --diff-filter=ACMRT -- '*.py' | xargs -r uv run python -m py_compile
```

Result: passed.

## Smoke Checks

- `uv run zhenguo --version` passed and printed `ZhenGuo v0.13.0 ...`.
- Dashboard smoke passed on port `9121` with a temporary `ZHENGUO_HOME`;
  `/api/status` returned HTTP 200.

## Focused Tests

Initial H4 focused regression:

```text
216 passed in 68.79s
```

Covered skill utils, zhenguo tools MCP server, Codex runtime migration/switch,
Google OAuth skill setup, provider attribution headers, ACP auth/server, and
zhenguo state resume-session resolution.

Real H4 regressions found and fixed:

- `zhenguo_cli.doctor` still imported `_HERMES_USER_AGENT`.
- `tests/zhenguo_cli/test_model_validation.py` still expected the old
  `hermes-cli/` user-agent prefix.

After the fix:

```text
46 passed, 3 skipped
```

Supplementary API/user-facing cleanup regression:

```text
184 passed, 101 warnings
33 passed
```

Covered API server model/platform/capabilities responses, multimodal API server
requests, Email IMAP ID, backup repo exclusion, and profile export/clone
infrastructure exclusion, plus gateway update/restart, relaunch, and kanban
dispatcher binary resolvers.

## Two-Step Pytest

Logs:

- `docs/benchmarks/pytest-h4-stepA.log`
- `docs/benchmarks/pytest-h4-stepB.log`

Step A summary:

```text
27 failed, 18856 passed, 161 skipped, 186 warnings in 567.98s (0:09:27)
```

Step A failure classification:

- The five LSP failures are caused by a stale empty `/tmp/.git` directory in
  this machine. Re-running the same tests with `TMPDIR=/home/asfos/pytest-tmp`
  and `-n0` made all five pass.
- Nineteen Step A failures passed in targeted rerun and are xdist worker
  home/env isolation noise.
- Three kanban dashboard home-channel tests still expect Discord. Z2 deleted
  `gateway/platforms/discord.py`; this is a pre-existing stale test expectation
  rather than an H4 rename regression.

Step B summary:

```text
1 failed, 92 passed in 186.29s (0:03:06)
```

Step B failure matches H3/H2:

```text
tests/run_agent/test_real_interrupt_subagent.py::TestRealSubagentInterrupt::test_interrupt_child_during_api_call
```

## Residual Allowed Hermes References

Remaining `Hermes` / `hermes` references are allowed when they are:

- Fork attribution or upstream references (`README`, `UPSTREAM.md`, `LICENSE`).
- `hermes-agent.nousresearch.com` upstream docs URL placeholders with
  `TODO(Z8)`.
- Z8 deployment artifacts (`hermes-gateway`, `ai.hermes.gateway`).
- Local variable/test fixture names such as `hermes_home` where renaming would
  be cosmetic.
- Historical docs and benchmark logs.
- `source/` or `optional-skills/`.
- Real Nous Hermes model-family names in red-teaming/model examples.

## Commit Status

No commit or merge has been made. Per repository rules, this branch is ready
for user review; the user decides whether to commit, merge, and delete the
branch.
