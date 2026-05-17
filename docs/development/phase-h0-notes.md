# Phase H0 Notes — Hermes Residue Baseline

Date: 2026-05-17
Branch: `codex/phase-h-cleanup`
Base commit: `9aa735a25`

## Scope

H0 does not change runtime code. It freezes the current Hermes residue shape so
H1-H4 cleanup can be verified mechanically.

## Baseline Counts

| Dimension | Command | Count |
|---|---|---:|
| Python files containing `[Hh]ermes` in active code/test/script targets | `rg -l "[Hh]ermes" -g '*.py' zhenguo_cli gateway agent tools tests scripts run_agent.py cli.py \| wc -l` | 693 |
| CLI / user-visible command alias files in H1 targets | `rg -l "\\bhermes\\b\\|\\bhermes-agent\\b\\|\\bhermes-acp\\b" pyproject.toml scripts zhenguo_cli README.md README.zh-CN.md web/src/lib/api.ts \| wc -l` | 89 |
| Env / data-dir fallback files | `rg -l "HERMES_HOME\\|HERMES_HOME_MODE\\|\\.hermes" -g '*.py' -g '*.sh' -g '*.ps1' zhenguo_cli gateway agent tools tests scripts cli.py run_agent.py \| wc -l` | 393 |
| `hermes_*` module import files | `rg -l "from hermes_\\|import hermes_" -g '*.py' zhenguo_cli gateway agent tools tests scripts cli.py run_agent.py \| wc -l` | 156 |
| Non-history Markdown files containing `[Hh]ermes` | `rg -l "[Hh]ermes" -g '*.md' -g '!docs/development/phase-*' -g '!docs/benchmarks/**' -g '!source/**' -g '!web/node_modules/**' . \| wc -l` | 263 |

Root-level Hermes files currently present:

```text
./hermes
./hermes-already-has-routines.md
./hermes_bootstrap.py
./hermes_constants.py
./hermes_logging.py
./hermes_state.py
./hermes_time.py
```

Known single web frontend residue:

```text
web/src/lib/api.ts:412:  hermes_home?: string;
```

## Pytest Baseline

`phase-h-plan.md` says `docs/benchmarks/pytest-z6.log` exists, but the current
repository stores the Z6 baseline as split logs:

- `docs/benchmarks/pytest-z6-stepA.log`
- `docs/benchmarks/pytest-z6-stepB.log`

Z6 Step A summary:

```text
27 failed, 18663 passed, 163 skipped, 200 warnings, 9 errors in 733.17s (0:12:13)
```

Z6 Step B summary:

```text
1 failed, 92 passed in 186.49s (0:03:06)
```

The known Step B failure remains:

```text
tests/run_agent/test_real_interrupt_subagent.py::TestRealSubagentInterrupt::test_interrupt_child_during_api_call
```

## H1 Starting Points

- `pyproject.toml` still installs `hermes`, `hermes-agent`, and `hermes-acp`.
- Root `./hermes` launcher still exists.
- `scripts/install.sh` still creates a legacy `hermes` launcher.
- `README.md` and `README.zh-CN.md` still describe legacy CLI and data
  compatibility as current behavior.
- H2/H3-owned residue is intentionally not changed in H1: `HERMES_HOME`,
  `~/.hermes`, and `hermes_*.py` imports remain separate cleanup phases.
