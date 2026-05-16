# Baseline (Phase Z0)

- Date: 2026-05-16
- Upstream: https://github.com/NousResearch/hermes-agent.git
- Baseline commit: `559c6ad94aee03ddbd28b9480b9dabac292213a2`
- Baseline date: 2026-05-15 22:15:14 -0700
- Hermes version: 0.13.0
- Branch: `codex/z0-baseline`
- Prompt: `用一句话总结快速排序的核心思想。`
- Rounds: 10/provider

## Environment

- Host: WSL/Linux, working directory `/home/asfos/zhenguo`
- Python: CPython 3.11.15 via `uv run python --version`
- `uv`: 0.11.9
- Node.js: v22.19.0
- `npm`: 10.9.3
- Python dependencies:
  - `uv sync` succeeded.
  - `uv sync --extra dev --extra web` succeeded for test and dashboard checks.
  - `uv sync --extra dev --extra web --extra messaging` succeeded for API server smoke checks.
- Web dependencies: `cd web && npm install` succeeded; npm reported 1 critical audit finding. This is recorded as baseline risk and was not fixed in Z0.

Note: upstream now declares `requires-python = ">=3.11"`, so `uv` used CPython 3.11.15 rather than the 3.13 assumption in the original plan.

## Latency

Measured through the Hermes OpenAI-compatible API server using `docs/benchmarks/bench_first_token.py`.

| Provider | Model | p50 first-token (ms) | p95 first-token (ms) | p50 total (ms) | p95 total (ms) | Raw data |
|---|---|---:|---:|---:|---:|---|
| custom | gpt-5.5 | 4275.93 | 4544.97 | 5179.19 | 5715.04 | `docs/benchmarks/bench-custom.jsonl` |
| deepseek | deepseek-chat | 1023.12 | 2335.46 | 1463.89 | 2835.09 | `docs/benchmarks/bench-deepseek.jsonl` |

## Pytest Baseline

Command:

```bash
uv run pytest -q 2>&1 | tee docs/benchmarks/pytest-baseline.log
```

Result:

```text
145 failed, 22665 passed, 185 skipped, 64 warnings, 18 errors in 714.43s (0:11:54)
```

Full log: `docs/benchmarks/pytest-baseline.log`.

Major baseline issues include missing optional `acp` imports and API/webhook import errors in the first full test run. The log intentionally captures the first baseline run; later smoke setup installed the `messaging` extra to validate the API server.

## Smoke

- Dashboard: original Hermes was already listening on `127.0.0.1:9119`, so the Z0 checkout was started on `127.0.0.1:9120`; `curl /` returned HTTP 200.
- Gateway/API server: original Hermes was already using `8642/8643`, so Z0 used a temporary `HERMES_HOME` and API port `8652`.
- API smoke endpoints:
  - `GET /health`: HTTP 200 JSON response.
  - `GET /v1/models`: HTTP 200 JSON response.
- The temporary Z0 gateway exited with code 1 after SIGTERM, matching existing gateway behavior for an unexpected termination signal.

## Env Issues

- Existing original Hermes processes were left running and were not killed:
  - dashboard on `127.0.0.1:9119`
  - gateway/API on `127.0.0.1:8642` / `127.0.0.1:8643`
- Temporary benchmark and smoke homes were removed after use:
  - `/tmp/zhenguo-z0-bench-custom`
  - `/tmp/zhenguo-z0-bench-deepseek`
  - `/tmp/zhenguo-z0-gateway`
- Port `8652` was confirmed no longer listening after the API smoke test.
- No `origin` remote was created or pushed in Z0.

