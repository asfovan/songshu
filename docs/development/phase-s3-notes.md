# Phase S3 Notes — Python module/package mass rename

Date: 2026-05-21
Branch: `codex/phase-s3-rename`
Base commit: `447c721ba`

---

## 1. Scope recap

按 `phase-s3-plan.md` 执行 Python 模块路径层改名:

- 根模块 `zhenguo_{bootstrap,constants,logging,state,time}.py` 改为 `songshu_*`.
- Python 包 `zhenguo_cli/` 改为 `songshu_cli/`.
- MCP server 模块 `agent/transports/zhenguo_tools_mcp_server.py` 改为 `songshu_tools_mcp_server.py`.
- 测试目录/文件同步改名:`tests/zhenguo_cli/` -> `tests/songshu_cli/`,`tests/zhenguo_state/` -> `tests/songshu_state/`,顶层 `test_zhenguo_*.py` 改为 `test_songshu_*.py`.
- 全仓 Python import、monkeypatch/importlib dotted string、pyproject entry point/package 配置同步到 `songshu_*`.
- 非 Python 的真实模块路径也同步:install scripts、Nix checks、Vite `outDir`、TUI parity test、systemd service template ExecStart.

S4 边界仍保留:短横线 `zhenguo-*` registry/toolset keys、`"zhenguo-agent"` skill identity、`@zhenguo/ui`、`skills/autonomous-ai-agents/zhenguo-agent/` 目录名、Homebrew formula 文件名、provider 目录 `plugins/model-providers/zhenguo-api/`。

---

## 2. Validation

### 2.1 Static grep

```text
old root files: 0
old cli dir: 0
old transport files: 0
old test dirs: 0
old top tests: 0
old python imports: 0
old transport imports: 0
old double quoted dotted strings: 0
old single quoted dotted strings: 0
old cli slash strings: 0
pyproject old modules: 0
```

S4 boundary check:

```text
zhenguo-agent py strings: 84
zhenguo registry keys: 236
@zhenguo/ui: 83
skill dir: 1
homebrew formula: 1
provider dir: 1
```

`skills/autonomous-ai-agents/zhenguo-agent/SKILL.md` intentionally still contains old module-path notes because the whole skill directory is S4 scope.

### 2.2 Smoke

```text
uv run songshu --version
Songshu v0.13.0 (2026.5.7)

uv run python -c "import songshu_cli; import songshu_constants; import songshu_bootstrap; import songshu_logging; import songshu_state; import songshu_time; print('new imports ok')"
new imports ok

uv run python -c "import zhenguo_cli"
PASS: zhenguo_cli gone

uv run python -c "import zhenguo_constants"
PASS: zhenguo_constants gone

uv run songshu-agent --help
passed

uv run songshu-acp --help
passed

uv run python -m compileall -q songshu_constants.py songshu_cli agent tools gateway plugins cron acp_adapter
passed

bash -n scripts/install.sh
passed

SONGSHU_HOME=/tmp/songshu-s3-smoke uv run songshu dashboard --no-open --port 0
passed

(cd web && npm run build)
passed; output went to songshu_cli/web_dist and was removed before commit because web_dist is not tracked
```

Notes:

- `phase-s3-plan.md` used `songshu dashboard --no-browser`; current CLI option is `--no-open`, so smoke used `--no-open`.
- Plain `uv sync --reinstall` removed optional dev/web deps in this environment. Re-ran as `uv sync --reinstall --extra all` before pytest so `pytest`, `fastapi`, `uvicorn`, `mcp`, etc. were present.

### 2.3 Targeted pytest

```text
tests/songshu_cli
3264 passed, 28 skipped in 149.78s

root module tests
325 passed, 5 skipped in 3.39s

tests/agent/transports/test_songshu_tools_mcp_server.py
9 passed in 1.16s

tests/plugins/model_providers/test_songshu_api_profile.py
7 passed in 1.09s

tests/test_tui_gateway_server.py
177 passed in 2.04s

tests/songshu_cli/test_dashboard_token.py
3 passed in 1.28s

tests/tools/test_terminal_tool_requirements.py
6 passed in 1.23s
```

### 2.4 Full pytest

First full run found two order-dependent failures in `tests/tools/test_terminal_tool_requirements.py`; the file passed alone. Fix: `model_tools.get_tool_definitions()` now defensively re-checks the live `tools.terminal_tool.check_terminal_requirements()` before exposing `terminal`, so module reload/registry check_fn drift cannot leak an unavailable terminal schema.

Final full run:

```text
18859 passed, 159 skipped, 198 warnings in 1431.04s (0:23:51)
pytest exit code: 0
K_after lines: 0
```

Log:`docs/benchmarks/pytest-s3-stepB.log` (ignored by git).

---

## 3. Fixes made during validation

- Updated `deploy/zhenguo-dashboard.service.template` and `deploy/zhenguo-gateway.service.template` ExecStart module paths to `songshu_cli.main`. File names remain S4 scope, but leaving old module paths made runtime fallback and templates diverge and failed systemd template tests.
- `songshu_logging._add_rotating_handler()` now lowers the target logger level to the handler level when needed. Without this, a direct INFO handler on a non-root logger could be filtered by root WARNING and fail its own helper test.
- `model_tools.get_tool_definitions()` now applies the live terminal availability check before exposing `terminal`, preventing stale registry check_fn state from leaking terminal tools in long xdist workers.

