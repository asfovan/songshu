# Phase H1 Notes - CLI Entry Cleanup

Date: 2026-05-17
Branch: `codex/phase-h-cleanup`
Base commit: `9aa735a25`

## Scope

H1 removes the Hermes command aliases and user-facing CLI entry points while
leaving H2/H3-owned compatibility surfaces intact:

- `HERMES_HOME`, `HERMES_HOME_MODE`, and `~/.hermes` remain for H2.
- `hermes_*` root modules and imports remain for H3.
- Fork attribution and historical docs remain for H4.
- Legacy systemd unit detection still recognizes old `hermes gateway` unit
  text internally so existing cleanup code can identify stale services.

## Changes

- Removed `hermes`, `hermes-agent`, and `hermes-acp` console scripts from
  `pyproject.toml`.
- Removed the root `./hermes` launcher.
- Removed install-time creation of legacy `hermes` launchers from
  `scripts/install.sh` and `setup-zhenguo.sh`.
- Updated installer, Open WebUI helper, README, web status type, CLI help,
  completion, tips, banners, and command hints to show `zhenguo`.
- Updated CLI tests that asserted old user-facing `hermes ...` command text.

### Post-review supplements (2026-05-17, approved by user during H1 verification)

- `git mv scripts/hermes-gateway scripts/zhenguo-gateway` and rewrote the
  user-facing docstring, argparse epilog, and `print(...)` text inside the
  script. `SERVICE_NAME = "hermes-gateway"` and the macOS launchd label
  `ai.hermes.gateway` are intentionally kept (with an inline comment) — they
  are the live systemd unit name and LaunchAgent label tracked by
  `zhenguo_cli/gateway.py` and `gateway/status.py` (`_GATEWAY_KIND`), and
  renaming them is a cross-file deployment-impacting change owned by a later
  phase.
- Deleted `hermes_cli/` (backward-compat alias module — no actual imports;
  only string markers in `zhenguo_cli/gateway.py:1577-1578` reference the
  name, and those are systemd-unit ExecStart detection literals, not Python
  imports).
- Deleted `hermes_agent.egg-info/` (build artifact already gitignored at
  `.gitignore:51`; `uv sync` regenerates it as `zhenguo.egg-info/` because
  `pyproject.toml` now declares `name = "zhenguo"`).
- Deleted root `hermes-already-has-routines.md` (historical research note
  the original H-plan scheduled for H4; moved forward here since the user
  asked for unused root `hermes_*` items to be cleared as part of H1
  verification).

The five remaining root `hermes_*.py` modules
(`hermes_bootstrap` / `hermes_constants` / `hermes_state` / `hermes_time` /
`hermes_logging`) are left in place — 211 files still import them, and the
rename is owned by H3.

## Mechanical Checks

Console scripts:

```text
zhenguo
zhenguo-acp
zhenguo-agent
```

Root launcher:

```text
root hermes launcher absent
```

Direct user-command grep:

```text
rg 'hermes\s+(setup|config|gateway|debug|fallback|model|doctor|login|kanban|hooks|tools|update|status|dashboard|chat|dump|logs|whatsapp|proxy|curator|profile)\b|hermes --tui|hermes -z|hermes -p' \
  zhenguo_cli scripts/install.sh scripts/install.ps1 setup-zhenguo.sh scripts/setup_open_webui.sh README.md README.zh-CN.md web/src/lib/api.ts
```

Only the internal legacy systemd unit markers remain:

```text
zhenguo_cli/gateway.py:1579:    " hermes gateway ",
zhenguo_cli/gateway.py:1580:    "/hermes gateway ",
```

Other checks:

- `bash -n scripts/install.sh`
- `bash -n setup-zhenguo.sh`
- `bash -n scripts/setup_open_webui.sh`
- `uv run zhenguo --help | rg -n 'hermes|Hermes' || true` returned no lines.

## Targeted Regression

- `tests/zhenguo_cli`: 3297 passed, 29 skipped.
- H1 assertion-fix batches:
  - 334 passed.
  - 257 passed.
  - 204 passed, 3 skipped.
  - 27 passed.
  - 16 passed.
- H1 Step A-only delta check:
  - 13 Step A diff cases in codex/kanban were rerun directly.
  - Result: 13 passed.

## Two-Step Pytest

Logs:

- `docs/benchmarks/pytest-h1-stepA.log`
- `docs/benchmarks/pytest-h1-stepB.log`

Step A summary:

```text
38 failed, 18656 passed, 161 skipped, 178 warnings, 9 errors in 731.42s (0:12:11)
```

Step B summary:

```text
1 failed, 92 passed in 186.06s (0:03:06)
```

Known Step B failure remains unchanged from Z6:

```text
tests/run_agent/test_real_interrupt_subagent.py::TestRealSubagentInterrupt::test_interrupt_child_during_api_call
```

## Step A Delta Notes

Compared with `pytest-z6-stepA.log`, the H1 full Step A failure list has 13
additional items in `test_codex_cli_model_picker.py`, `test_kanban_boards.py`,
and `test_kanban_db.py`. They all passed when rerun directly in one focused
command. The captured full-run failure paths show worker-local state leaked
from an earlier profile/home test path, which matches the existing xdist
environment-isolation failure class already documented in the project outline.

H1 changed command entry points and display strings only; no codex catalog,
kanban path, or dispatcher behavior was changed.
