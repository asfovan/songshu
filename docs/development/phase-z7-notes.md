# Phase Z7 cleanup notes

> Date: 2026-05-19
> Branch: `phase-z7-cleanup`
> Status: branch validation complete; not committed, not merged.

## Scope completed

- Removed Nous Research integration from active Python/Web paths and provider/config surfaces.
- Removed legacy `hermes.service` detection paths for pre-Z1 systemd units.
- Renamed built-in platform toolset keys from `hermes-*` to `zhenguo-*`, including:
  - `zhenguo-cli`, `zhenguo-cron`, `zhenguo-telegram`, `zhenguo-email`, `zhenguo-feishu`, `zhenguo-wecom`, `zhenguo-wecom-callback`
  - `zhenguo-acp`, `zhenguo-api-server`, `zhenguo-webhook`, `zhenguo-gateway`
- Added in-memory config migration for old `hermes-*` toolset keys in top-level `toolsets`, `disabled_toolsets`, and per-platform `platform_toolsets`.
- Switched plugin platform auto-generated toolset names to the `zhenguo-<platform>` prefix.

## Deliberate exceptions

- `providers/base.py` still emits the `hermes-cli/<version>` User-Agent. This is an intentional compatibility exception from the Z7 plan.
- `hermes-acp` remains as a deprecated console script compatibility entry, with tests covering the release manifest.
- `hermes-gateway` remains in runtime/systemd compatibility paths and live-system guard tests. This is the service/runtime kind, not a toolset registry key.

## Grep verification

- Nous residual grep:
  - `rg -n --glob '*.py' '\bnous\b|\bNOUS\b|NOUS_|nousresearch' tests zhenguo_cli agent tools cli.py run_agent.py model_tools.py toolsets.py toolset_distributions.py scripts/build_model_catalog.py datagen-config-examples/web_research.yaml web/src web/vite.config.ts`
  - Result: no matches.
- Legacy `hermes.service` grep:
  - `rg -n 'hermes\.service|_LEGACY_SERVICE|_LEGACY_UNIT|_find_legacy_hermes|has_legacy_hermes_units|hermes_cli\.main gateway' --glob '*.py'`
  - Result: no matches.
- Old toolset key grep:
  - `rg -n "['\"](hermes-cli|hermes-cron|hermes-telegram|hermes-email|hermes-feishu|hermes-wecom|hermes-wecom-callback|hermes-acp|hermes-api-server|hermes-webhook|hermes-gateway)" --glob '*.py'`
  - Result: only migration/compat/runtime exceptions listed above.

## Test verification

- Targeted Z7 suite:
  - `TMPDIR=/home/asfos/pytest-z7 uv run pytest -n0 tests/test_toolsets.py tests/zhenguo_cli/test_tools_config.py tests/gateway/test_api_server_toolset.py tests/acp/test_server.py tests/acp/test_mcp_e2e.py tests/acp/test_session.py tests/acp_adapter/test_acp_commands.py tests/zhenguo_cli/test_config.py -q`
  - Result: `270 passed in 7.32s`.
- CLI smoke:
  - `uv run python -m zhenguo_cli.main --help`
  - Result: passed; help text shows ZhenGuo entry points.
  - `uv run python -m zhenguo_cli.main doctor`
  - Result: passed; no Nous mention. Existing local profile warnings remain environmental.
- Import smoke:
  - `uv run python -c 'import zhenguo_cli.auth; import zhenguo_cli.config; import toolsets'`
  - Result: passed; emitted only the existing local `ZHENGUO_HOME` profile fallback warning.
- Frontend build:
  - `(cd web && npm run build)`
  - Result: passed; rebuilt `zhenguo_cli/web_dist`.
- Full serial pytest:
  - `TMPDIR=/home/asfos/pytest-z7 uv run pytest -x -n0 -q`
  - Result: `18851 passed, 159 skipped, 9 deselected, 176 warnings in 4638.21s (1:17:18)`.

## Notes

- The earlier hidden-temp failure in `tests/tools/test_search_hidden_dirs.py::TestFindExcludesHiddenDirs::test_find_still_returns_visible_files` did not reproduce with visible `TMPDIR=/home/asfos/pytest-z7`.
- Dashboard restart/listen check was not run in this pass to avoid conflicting with the Hermes baseline dashboard on port `9119`; the production frontend build succeeded.
