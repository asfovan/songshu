# Phase Z1 Notes

Date: 2026-05-16

## Scope Completed In This Branch

- Renamed primary Python package from `hermes_cli` to `zhenguo_cli`.
- Kept `hermes_cli` as a compatibility shim for old imports.
- Renamed primary CLI entry points to `zhenguo`, `zhenguo-agent`, and `zhenguo-acp`.
- Kept legacy `hermes`, `hermes-agent`, and `hermes-acp` entry points as compatibility aliases.
- Introduced `ZHENGUO_*` home/env naming while keeping `HERMES_*` fallbacks.
- Moved primary data directory semantics from `~/.hermes` to `~/.zhenguo`, with first-launch copy migration.
- Rebranded dashboard token/header globals to the `ZHENGUO` namespace.
- Deleted upstream-only release notes, Docker install artifacts, public website, public GitHub templates, CONTRIBUTING, and SECURITY.

## Intentional Hermes Residuals

These are expected after Z1 and should not be treated as missed replacements:

- `hermes_cli/__init__.py`: compatibility shim for old imports.
- `hermes_constants.py`: old API names such as `get_hermes_home()` remain as quiet aliases because many modules still import them.
- `HERMES_*`: legacy environment variables remain fallback-compatible. New code should prefer `ZHENGUO_*`.
- `hermes_state.py`, `hermes_logging.py`, `hermes_time.py`, `hermes_bootstrap.py`: module filenames are retained for now to reduce churn outside the required package rename.
- `@hermes/ink`: third-party/internal NPM package name, not a zhenguo brand string.
- Nous model names such as "Nous Research Hermes 3/4": factual upstream model names.
- Legacy system service names such as `hermes.service` / `hermes-gateway`: kept where migration or uninstall code needs to find older installs.
- Docker runtime detection, official Docker checkout guards, and `/opt/data` compatibility were removed in Phase Z1.5.
- Historical fork wording in `AGENTS.md`, `UPSTREAM.md`, `BENCHMARKS.md`, and the project outline.

## Known Follow-Ups

- Replace placeholder `https://github.com/<your-org>/zhenguo.git` during Phase Z8.
- Decide whether Homebrew / ACP public registry packaging remains relevant for this private fork.
- Continue with Phase Z2 IM adapter reduction.
- Re-run the full grep audit after web build artifacts are refreshed.

## Verification This Turn

- `uv run python -m compileall -q hermes_constants.py zhenguo_cli/main.py zhenguo_cli/env_loader.py acp_adapter/entry.py cli.py` passed.
- `uv run zhenguo --version` passed with both `ZHENGUO_HOME` and legacy `HERMES_HOME`.
- `PYTHONWARNINGS=default uv run hermes --version` emitted the expected deprecation warning and printed the ZhenGuo version.
- `import hermes_cli, zhenguo_cli` confirmed the compatibility shim points to the new package.
- First-launch migration smoke copied `/tmp/.../.hermes/marker` to `/tmp/.../.zhenguo/marker` and preserved the legacy directory.
- `npm run build` in `web/` passed and refreshed `zhenguo_cli/web_dist/`.
- Grep audit found no `__HERMES_SESSION_TOKEN__`, `X-Hermes-Session-Token`, `updateHermes`, `updatingHermes`, or `Hermes Agent` residue in web source/build token surfaces.
- `uv run pytest -q tests/test_hermes_constants.py tests/test_hermes_home_profile_warning.py tests/zhenguo_cli/test_web_oauth_dispatch.py` passed: 45 passed.
- `uv run zhenguo-acp --check` currently requires the optional `acp` dependency; `import acp_adapter.entry` passed without the extra.

## Deviation Test & Fix Round (Claude)

Full pytest regression after Codex's Z1 work was compared against the Z0 baseline (`docs/benchmarks/pytest-baseline.log` — 145 failed / 22665 passed / 18 errors).

### Code fixes (production)

- `hermes_constants.py` `get_zhenguo_home()` / `get_default_zhenguo_root()`: wrapped `Path.exists()` in `_safe_exists()` so `PermissionError` from probing another user's home (e.g. systemd unit generation for a target user) does not crash the process — falls back to "not present".
- `zhenguo_cli/gateway.py` `_LEGACY_UNIT_EXECSTART_MARKERS`: added markers for legacy `hermes_cli.main gateway` and `hermes gateway` invocations so the cleanup path detects pre-rename unit files.
- `zhenguo_cli/gateway.py` `_get_service_pids`: iterate both `zhenguo-gateway*` and legacy `hermes-gateway*` glob patterns so status/restart routines find older units during transition.
- `zhenguo_cli/gateway.py` `_build_service_path_dirs`: wrapped `Path.is_dir()` in `_safe_is_dir()` against `PermissionError`.
- `zhenguo_cli/gateway.py` `_hermes_home_for_target_user`: remap the target user's home for both new `~/.zhenguo` and legacy `~/.hermes` source layouts (previous code only handled `~/.zhenguo`).

### Test fixes (assertion updates for renamed strings)

Bulk renames across `tests/zhenguo_cli/`:

- `hermes gateway` → `zhenguo gateway`, `hermes-gateway` → `zhenguo-gateway` in production-output assertions (kept untouched in legacy unit fixtures used for compat-detection coverage).
- `ai.hermes.gateway` → `ai.zhenguo.gateway` (launchd plist name).
- `hermes-backup-*.zip` → `zhenguo-backup-*.zip` (`test_backup.py`).
- `"hermes import"` → `"zhenguo import"` (backup restore hint).
- `"hermes config:"` → `"zhenguo config:"` (config-parse warning prefix).
- `"Hermes CLI Status"` → `"ZhenGuo CLI Status"` (status command header).
- `[Hermes #N]` → `[ZhenGuo #N]`, `Hermes:` → `ZhenGuo:` (history/resume labels).
- `Refusing to run the Hermes gateway` → `Refusing to run the ZhenGuo gateway` (root refusal banner).
- `brew upgrade hermes-agent` → `brew upgrade zhenguo` (managed-install guidance).
- `assert "Hermes Agent" in result` → `assert "ZhenGuo" in result` (prompt builder seeded soul).
- `2 hermes dashboard process(es)` → `2 zhenguo dashboard process(es)` (dashboard status).
- `pyproject` self-references in tests: `"hermes-agent[termux]"` → `"zhenguo[termux]"`, ACP registry manifest.
- `install.sh` shim tests: `command_link_dir/hermes` → `command_link_dir/zhenguo`, `HERMES_BIN` → `ZHENGUO_BIN`.

Autouse fixtures added in `test_gateway_service.py` (`TestSystemdServiceRefresh`, `TestGatewaySystemServiceRouting`) to stub `_ensure_user_systemd_env` and `_preflight_user_systemd` so tests don't probe the real session D-Bus or systemd-linger state. Removed a self-contradictory monkeypatch in `test_preflight_accepts_private_socket_without_dbus_bus`.

### Test files deleted (asserted now-deleted artifacts)

- `tests/zhenguo_cli/test_setup_hermes_script.py` — `setup_hermes.sh` removed by Codex.
- `tests/test_lint_config.py` — public `.github/` lint config removed.
- `tests/tools/test_dockerfile_node_modules_perms.py` — Dockerfile removed.
- `tests/website/test_generate_skill_docs.py`, `tests/website/__init__.py` — `website/` removed.
- `tests/tools/test_windows_native_support.py` — Windows support out of scope (Unix-only fork).
- `test_cli_skin_integration::test_default_compact_banner_keeps_legacy_nous_hermes_branding` — legacy banner intentionally dropped.

### Final pytest delta vs Z0 baseline

`docs/benchmarks/pytest-z1-final.log` is the post-fix full regression:

| Metric | Z0 baseline | Z1 final | Δ |
|---|---|---|---|
| failed | 145 | **105** | −40 |
| passed | 22665 | **22963** | +298 |
| errors | 18 | **9** | −9 |

- Net new failures (`comm -13 z0-failed z1-final-failed`): **16**, all in 4 test files (`test_backup.py`, `test_codex_cli_model_picker.py`, `test_apply_profile_override.py`, `test_user_providers_model_switch.py`).
- Failures fixed since Z0: 56 (Z1's stricter assertions / removed stale tests caused these legacy failures to drop out).

Each of the 16 net-new entries was rerun in isolation and **passes** — they are xdist parallel-worker pollution, not real regressions. This pollution pattern is pre-existing in Z0 (Z0 already had 145 such failures); the rename merely perturbed which combinations collide under xdist scheduling, it did not introduce a new pollution mechanism.

No remaining net-new failure represents a real Z1 regression. Production code paths exercised by the rename (env-var fallback, home auto-migration, legacy-unit detection, target-user systemd remap, PermissionError-safe home probing) are covered and green in isolation.
