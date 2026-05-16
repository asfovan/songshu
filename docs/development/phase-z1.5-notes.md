# Phase Z1.5 Notes

Date: 2026-05-16
Branch: `phase-z1.5-docker-removal`

## Scope Completed

- Removed code-side container self-detection: `is_container()`, private container helpers, `/.dockerenv` checks, and `/opt/data` home defaults.
- Removed the Docker terminal backend implementation and config/env bridge while keeping a clear error for old configs that still set `terminal.backend: docker`.
- Removed gateway official-Docker checkout/root guards and Docker-specific start/install guidance.
- Removed browser/runtime Docker-specific launch hints and Camofox Docker setup guidance.
- Removed Docker backend branches from terminal, code execution, file, skill, approval, credential, runner, and gateway startup paths.
- Updated tests from Docker backend semantics to supported local, modal, ssh, singularity, or generic remote-sandbox semantics.

## Deleted Files

- `tools/environments/docker.py`
- `tests/tools/test_docker_find.py`
- `tests/tools/test_docker_environment.py`
- `tests/tools/test_file_tools_container_config.py`
- `tests/tools/test_dockerfile_pid1_reaping.py`
- `tests/zhenguo_cli/test_container_aware_cli.py`

## Allowed Residuals

- `docker://...` image URIs remain valid for Singularity/Apptainer and are intentionally kept.
- `optional-skills/migration/openclaw-migration/scripts/openclaw_to_hermes.py` still contains historical Docker migration fields.
- `tests/tools/test_terminal_config_env_sync.py` intentionally references `TERMINAL_DOCKER_*` to prevent the removed env bridge from returning.
- `tools/terminal_tool.py` and `zhenguo_cli/setup.py` still recognize old `docker` backend config only to emit an explicit Z1.5 removal message.
- Dockerfile LSP support, `.docker` credential safety checks, `docker.sock` blocklists, and command-safety patterns are not zhenguo runtime deployment support.
- Matrix e2e docker-compose fixtures are outside Z1.5 and expected to disappear during the later IM-adapter reduction.

## Verification

- Strict grep for `is_container`, `is_in_docker`, `/.dockerenv`, `/opt/data`, `_is_official_docker_checkout`, `HERMES_ALLOW_ROOT_GATEWAY`, `_exec_in_container`, `_running_in_docker`, and `get_container_exec_info` now only hits the intentional `TERMINAL_DOCKER_*` regression test.
- Docker config-key grep for `docker_image`, `docker_forward_env`, `docker_env`, `docker_volumes`, `docker_mount_cwd`, `docker_run_as_host_user`, and `docker_extra_args` only hits the allowed OpenClaw migration script.
- `uv run python -m compileall -q hermes_constants.py zhenguo_cli tools gateway agent cli.py batch_runner.py mini_swe_runner.py` passed.
- `uv run zhenguo --version` passed: `ZhenGuo v0.13.0 (2026.5.7)`.
- `uv run zhenguo doctor` completed without Docker/container runtime wording. It reported existing local setup issues only: broken legacy `~/.local/bin/hermes` symlink and missing optional API keys.
- `uv run zhenguo setup --help` shows that the plan's `setup --print-config` check is not available in the current CLI.
- Z1.5 focused regression suite passed: `318 passed in 3.18s`.
- Full `uv run pytest -q` was logged to `docs/benchmarks/pytest-z1.5.log`: `200 failed, 22789 passed, 158 skipped, 251 warnings, 9 errors in 617.71s`. This suite remains polluted by ACP optional dependency errors and unrelated Discord/provider/plugin/profile/kanban/update failures; focused Z1.5 coverage is green.

