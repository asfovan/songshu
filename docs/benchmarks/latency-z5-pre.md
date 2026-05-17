# Latency Z5 Pre-Baseline

Date: 2026-05-17

## Status

Baseline collected on 2026-05-17 against the current Z5 branch state
(`agent/latency_trace.py` instrumentation + audits; no Z5.1 / Z5.2 perf changes
landed yet). Two providers, 10 rounds each, single-prompt streaming chat
completion through the OpenAI-compatible `/v1/chat/completions` endpoint.

- Bench script: `docs/benchmarks/bench_first_token.py`
- Per-round JSONL: `docs/benchmarks/bench-z5-pre-{custom,deepseek}.jsonl`
- Gateway HOMEs: `~/.zhenguo-bench/{custom,deepseek}/config.yaml` (out-of-repo, 0600)
- Bench-side bearer + provider keys: `~/.zhenguo-bench/bench.env` (out-of-repo, 0600)

## Command

```bash
source ~/.zhenguo-bench/bench.env

# Per provider (one at a time — different HERMES_HOME per run):
HERMES_HOME="$BENCH_ROOT/custom" \
  API_SERVER_ENABLED=true API_SERVER_KEY="$ZHENGUO_BENCH_KEY" \
  API_SERVER_HOST=127.0.0.1 API_SERVER_PORT=8662 \
  uv run zhenguo gateway run &

uv run python docs/benchmarks/bench_first_token.py \
  --base-url http://127.0.0.1:8662/v1 \
  --api-key "$ZHENGUO_BENCH_KEY" \
  --provider custom --model gpt-5.5 --rounds 10 \
  > docs/benchmarks/bench-z5-pre-custom.jsonl
```

For DeepSeek, also export `DEEPSEEK_API_KEY` (already in `bench.env`) — the
DeepSeek profile resolves the upstream key via env var, not via the
`providers.deepseek.api_key` config field.

## Results — Client-side (authoritative for first_token KPI)

Measured by `bench_first_token.py` from the client side (parses SSE deltas,
times from POST start to first non-empty `content` / `reasoning_content`
delta).

| provider | model | rounds | p50 first | p95 first | p50 total | p95 total | min ft | max ft |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| custom | gpt-5.5 | 10 | **4439.4** | **6176.9** | 5187.5 | 6968.8 | 3913.6 | 6176.9 |
| deepseek | deepseek-chat | 10 | **924.6** | **2031.6** | 1301.4 | 2543.2 | 738.6 | 2173.2 |

(All values in ms.)

## Z0 baseline (副指标对比)

From `BENCHMARKS.md` — hermes upstream baseline before fork. Comparison only,
not a hard pass/fail gate (Z1~Z4 already rewrote large surfaces).

| provider | Z0 p50 first | Z5-pre p50 first | Δ | Z0 p95 | Z5-pre p95 | Δ |
|---|---:|---:|---:|---:|---:|---:|
| custom | 4275.93 | 4439.4 | **+3.8 %** | 4544.97 | 6176.9 | **+35.9 %** |
| deepseek | 1023.12 | 924.6 | **-9.6 %** | 2335.46 | 2031.6 | **-13.0 %** |

Interpretation: roughly noise-band for custom p50; mild improvement for
deepseek p50 (likely Z3/Z4 prompt trim flowing through, since Z5 itself added
no perf changes); custom p95 widened — high upstream variance, single-host
run, no isolation from network jitter.

## Server-side trace summary (from `/health/detailed.latency`)

| provider | samples | recent_p50_ms | recent_p95_ms | total_p50_ms | total_p95_ms | llm_first_token_p50_ms |
|---|---:|---:|---:|---:|---:|---:|
| custom | 10 | **null** | **null** | 5142.8 | 6559.4 | **null** |
| deepseek | 10 | **null** | **null** | 1297.8 | 2540.0 | **null** |

Server-side `total_ms` matches client-side total within ~4 ms (loopback
latency), confirming the `message_in` → `stream_end` brackets work.

## Instrumentation defect

⚠️ `first_token_ms` and `llm_first_token_ms` are `null` for **all 20** traces
recorded through the api_server path. The `first_delta` mark is never written:

- `agent/latency_trace.py::mark_current("first_delta")` is called from
  `run_agent.py:7913` (`_emit_content_delta`) and from `api_server.py:1187`
  (`_on_delta` SSE handler) — neither fires under the streaming chat
  completions path
- Other marks (`llm_call_start` set in agent code inside the executor thread —
  `run_agent.py:12838` / `:12849`) DO fire, so `copy_context()` propagation
  into the executor (`api_server.py:2848`) works for those marks
- This means the headline Z5 KPI metric (first_token_ms p50) cannot be read
  off the server. Client-side bench numbers above are authoritative for now

Root cause not pinned in this pass; candidates:

1. `_emit_content_delta` is bypassed when the agent uses the streaming SDK
   path (`_interruptible_streaming_api_call` may dispatch raw deltas via a
   different sink than the `stream_delta_callback` chain).
2. Stripped-text early return at `run_agent.py:7914` skips the first delta
   when it is whitespace-only — but subsequent non-empty deltas should still
   mark, so this alone does not explain 0/20.

Follow-up issue: needs an instrumented unit test that drives a real streaming
chat completion through `_handle_chat_completions` and asserts
`durations_ms.first_token_ms` is non-null.
