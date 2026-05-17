# Phase H3 Notes - Root Module Rename

Date: 2026-05-17
Branch: `codex/phase-h3-cleanup`
Base commit: `f6b99855f`

## Scope

H3 renames the five root `hermes_*.py` modules and their direct API surface:

- `hermes_bootstrap.py` -> `zhenguo_bootstrap.py`
- `hermes_constants.py` -> `zhenguo_constants.py`
- `hermes_state.py` -> `zhenguo_state.py`
- `hermes_time.py` -> `zhenguo_time.py`
- `hermes_logging.py` -> `zhenguo_logging.py`

The phase also renames the matching top-level test files and switches imports,
`importlib.reload(...)`, `sys.modules[...]`, `patch(...)`, and helper APIs such
as `display_hermes_home()` to their `zhenguo_*` names.

Out of scope for H3: unrelated `hermes_tools` sandbox API names, xAI helper
symbols such as `hermes_xai_user_agent`, plugin directory names, historical docs,
and `source/`.

## Changes

- Updated `pyproject.toml [tool.setuptools].py-modules` to list the five
  `zhenguo_*` modules.
- Renamed tests:
  - `tests/test_hermes_bootstrap.py` -> `tests/test_zhenguo_bootstrap.py`
  - `tests/test_hermes_constants.py` -> `tests/test_zhenguo_constants.py`
  - `tests/test_hermes_state.py` -> `tests/test_zhenguo_state.py`
  - `tests/test_hermes_state_wal_fallback.py` -> `tests/test_zhenguo_state_wal_fallback.py`
  - `tests/test_hermes_logging.py` -> `tests/test_zhenguo_logging.py`
- Renamed constants helper APIs:
  - `get_default_hermes_root()` -> `get_default_zhenguo_root()`
  - `get_hermes_dir()` -> `get_zhenguo_dir()`
  - `display_hermes_home()` -> `display_zhenguo_home()`
- Renamed `zhenguo_logging.setup_logging(hermes_home=...)` to
  `setup_logging(zhenguo_home=...)`.
- Cleaned non-attribution `Hermes` wording inside the five renamed modules.
- Replaced module-local marker attributes with `zhenguo_*` names.
- Updated `.gitignore` from `hermes_agent.egg-info/` to `*.egg-info/` so the
  regenerated `zhenguo.egg-info/` stays a build artifact.

## Mechanical Checks

Old root modules:

```text
ls hermes_*.py
```

Result: no files.

New root modules:

```text
zhenguo_bootstrap.py
zhenguo_constants.py
zhenguo_logging.py
zhenguo_state.py
zhenguo_time.py
```

H3 module-name grep:

```text
rg '\bhermes_(bootstrap|constants|state|time|logging)\b' -g '*.py' \
  -g '!source/**' -g '!optional-skills/**' -g '!docs/**' -g '!*.egg-info/**'
```

Result: no lines.

H3 helper API grep:

```text
rg '\b(get_default_hermes_root|get_hermes_dir|display_hermes_home)\b' -g '*.py' \
  -g '!source/**' -g '!optional-skills/**' -g '!docs/**' -g '!*.egg-info/**'
```

Result: no lines.

Build metadata:

- `uv sync` regenerated `zhenguo.egg-info/`.
- `zhenguo.egg-info/top_level.txt` lists `zhenguo_bootstrap`,
  `zhenguo_constants`, `zhenguo_logging`, `zhenguo_state`, and `zhenguo_time`.
- `top_level.txt` contains no H3 `hermes_*` module names.

## Smoke Checks

- `uv run python -c "import zhenguo_bootstrap, zhenguo_constants, zhenguo_state, zhenguo_time, zhenguo_logging"` passed.
- Changed Python files: `uv run python -m py_compile` passed.
- Targeted tests passed:

```text
346 passed, 5 skipped in 6.96s
```

- ACP entry tests passed after updating the check output expectation:

```text
11 passed in 1.77s
```

Collect-only:

```text
19136/19145 tests collected (9 deselected) in 5.35s
```

Notes:

- The first collect-only attempt reproduced the known ACP optional dependency
  collection errors. Installing the `acp` extra made collection clean.
- `docs/benchmarks/pytest-h3-collect.log` stores the final clean collect log.

Dashboard smoke:

- Started `uv run zhenguo dashboard --port 9119 --no-open` with a temporary
  `ZHENGUO_HOME`.
- `curl http://127.0.0.1:9119/api/status` returned HTTP 200 and reported the
  temporary `zhenguo_home`.
- The dashboard smoke process was terminated with SIGTERM.

Gateway smoke:

- Port `8642` was already occupied by a pre-existing process, so the smoke used
  an isolated temporary `ZHENGUO_HOME`.
- `timeout --signal=SIGTERM 10 uv run zhenguo gateway run` reached the no-platforms
  running state and exited with `124`, matching the timeout/SIGTERM smoke pattern.

## Two-Step Pytest

Logs:

- `docs/benchmarks/pytest-h3-stepA.log`
- `docs/benchmarks/pytest-h3-stepB.log`

Step A summary:

```text
10 failed, 18873 passed, 161 skipped, 188 warnings in 659.18s (0:10:59)
```

Step A delta versus `pytest-h2-stepA.log`:

- H3-introduced failures found in the first Step A run:
  - 3 `tests/gateway/test_runner_startup_failures.py` failures from the
    `setup_logging(zhenguo_home=...)` keyword rename.
- Those failures were fixed and targeted rerun passed.
- Remaining H3 Step A failures are historical/environment classes:
  - LSP workspace `/tmp` discovery noise.
  - Kanban dashboard plugin home-state isolation noise.
  - Two transcription dotenv fallback tests failed only under the full xdist
    run; `tests/tools/test_transcription_dotenv_fallback.py` passed in
    isolation (`9 passed`).
- H3 Step A has no remaining failure attributable to the module rename.

Step B summary:

```text
1 failed, 92 passed in 186.37s (0:03:06)
```

Step B failure matches H2:

```text
tests/run_agent/test_real_interrupt_subagent.py::TestRealSubagentInterrupt::test_interrupt_child_during_api_call
```

## Commit Status

No commit or merge has been made. Per repository rules, this branch is ready
for user review; the user decides whether to commit, merge, and delete the
branch.
