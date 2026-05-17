# Phase H2 Notes - Home Env/Data Directory Cleanup

Date: 2026-05-17
Branch: `codex/phase-h2-cleanup`
Base commit: `2c673ecb4`

## Scope

H2 removes the data-directory compatibility layer:

- `HERMES_HOME` is no longer read as a fallback for `ZHENGUO_HOME`.
- `HERMES_HOME_MODE` is no longer read as a fallback for `ZHENGUO_HOME_MODE`.
- `~/.hermes/` is no longer used as a runtime data path.
- The first-run `~/.hermes` -> `~/.zhenguo` migration path is removed.

The following are intentionally left for later phases:

- Root module names such as `hermes_constants.py` remain for H3.
- Internal helper names such as `display_hermes_home()` remain until the H3
  module/API rename pass.
- Non-home `HERMES_*` runtime aliases still exist where config/env pruning has
  not yet removed them. H2 only owns `HOME` and `HOME_MODE`.
- Historical docs, `source/`, and most optional skill text remain out of scope.

## Changes

- Updated `hermes_constants.py` so `get_zhenguo_home()` reads only
  `ZHENGUO_HOME`, defaulting to `~/.zhenguo`.
- Removed the `get_hermes_home()` function and switched callers to
  `get_zhenguo_home()`.
- Stopped mirroring `ZHENGUO_HOME` / `ZHENGUO_HOME_MODE` into legacy env names.
- Removed first-launch `~/.hermes` migration logic from the CLI startup paths.
- Replaced runtime `~/.hermes/` path literals with `~/.zhenguo/` in production
  code, plugins, scripts, and tests covered by H2.
- Updated installers and bootstrap scripts:
  - `scripts/install.sh`
  - `scripts/install.ps1`
  - `setup-zhenguo.sh`
  - `scripts/setup_open_webui.sh`
  - `acp_adapter/bootstrap/bootstrap_browser_tools.{sh,ps1}`
- Added `docs/deploy.md` with the H2 breaking-change notice.
- Updated tests to use `ZHENGUO_HOME` / `.zhenguo` and renamed
  `tests/test_hermes_home_profile_warning.py` to
  `tests/test_zhenguo_home_profile_warning.py`.

## Mechanical Checks

Home env grep:

```text
rg -n 'HERMES_HOME|HERMES_HOME_MODE' -g '*.py' -g '*.sh' -g '*.ps1' -g '*.toml' \
  -g '!source/**' -g '!optional-skills/**' -g '!docs/**' -g '!zhenguo.egg-info/**'
```

Result: no lines.

Home helper grep:

```text
rg -n 'get_hermes_home' -g '*.py' \
  -g '!source/**' -g '!optional-skills/**' -g '!docs/**' -g '!zhenguo.egg-info/**'
```

Result: no lines.

Legacy data-path grep:

```text
rg -n '\.hermes/|\.hermes\\' -g '*.py' -g '*.sh' -g '*.ps1' \
  -g '!source/**' -g '!optional-skills/**' -g '!docs/**' -g '!zhenguo.egg-info/**'
```

Result: no lines.

Static checks:

- Changed Python files outside `source/`: `uv run python -m py_compile` passed.
- Changed shell scripts: `bash -n` passed.
- `pwsh` is not installed in this WSL environment, so PowerShell syntax parsing
  for `scripts/install.ps1` could not be run.

Behavior checks:

- `env -u HERMES_HOME uv run zhenguo --version` succeeded.
- `env HERMES_HOME=/tmp/foo uv run zhenguo --version` succeeded with the same
  version/project output.
- `env HERMES_HOME=/tmp/foo ZHENGUO_HOME= uv run python -c "from hermes_constants import get_zhenguo_home; print(get_zhenguo_home())"`
  printed `/home/asfos/.zhenguo`.

## Targeted Regression

- `tests/zhenguo_cli/test_config.py`
  `tests/test_zhenguo_home_profile_warning.py`
  `tests/test_hermes_constants.py`: 91 passed.
- `tests/zhenguo_cli/test_apply_profile_override.py`
  `tests/zhenguo_cli/test_gateway_service.py::TestZhenGuoHomeForTargetUser`
  `tests/zhenguo_cli/test_env_loader.py`
  `tests/zhenguo_cli/test_phase_z6_config_pruning.py`: 24 passed.
- H2 regression batch: 82 passed.
- Google workspace skill tests: 25 passed.

## Runtime Smoke

Dashboard:

- The original Hermes dashboard process on `127.0.0.1:9119` was terminated
  with SIGTERM after user approval.
- The original Hermes gateway process on `127.0.0.1:8642` was also terminated
  with SIGTERM after user approval, leaving the smoke-test ports clear.
- `uv run zhenguo dashboard --port 9119 --no-open` started successfully.
- `curl http://127.0.0.1:9119/api/status` returned HTTP 200.
- The status payload reported `zhenguo_home=/home/asfos/.zhenguo` and no
  `hermes_home` compatibility field.

Gateway:

- `zhenguo gateway run` has no `--dry-run` option.
- A short-lived smoke was run with an isolated temporary `ZHENGUO_HOME`.
- The gateway reached its running state, reported no enabled platforms, then
  handled SIGTERM through the normal shutdown phases.
- Exit code was 1, matching the current signal-shutdown behavior documented in
  the log for systemd `Restart=on-failure`.

## Two-Step Pytest

Logs:

- `docs/benchmarks/pytest-h2-stepA.log`
- `docs/benchmarks/pytest-h2-stepB.log`

Step A summary:

```text
13 failed, 18681 passed, 161 skipped, 178 warnings, 9 errors in 650.42s (0:10:50)
```

Step B summary:

```text
1 failed, 92 passed in 186.33s (0:03:06)
```

Step A delta versus `pytest-z6-stepA.log`:

```text
0 net-new failed tests
```

Remaining Step A failures are the known baseline classes: ACP optional
dependency collection errors, LSP workspace tests, kanban dashboard plugin
state, Vercel terminal requirement environment checks, and update hangup
protection output mirroring.

Known Step B failure remains unchanged:

```text
tests/run_agent/test_real_interrupt_subagent.py::TestRealSubagentInterrupt::test_interrupt_child_during_api_call
```

## Commit Status

No commit or merge has been made for H2 yet. Per repository rules, the branch
is ready for user review and the user decides whether to commit, merge, and
delete the branch.
