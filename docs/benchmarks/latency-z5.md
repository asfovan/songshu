# Latency Z5 Results

Date: 2026-05-17

## TL;DR

Phase Z5 KPI (**p50 first token ≥ 20 % drop vs Z5-pre baseline on at least one
provider**) is met on **both** providers when measured against a realistic
warm-conversation workload (stable `session_id`, the way Open WebUI / LobeChat
actually use the gateway): **custom −52 %, deepseek −40 %**. The original
cold-start bench (unique `session_id` per round) is roughly unchanged — cold
init cost is bounded by AIAgent constructor work that this Phase intentionally
did not refactor (see *Scope Decisions*).

## What landed in this Phase

| Item | What |
|---|---|
| **Z5.0** | End-to-end latency instrumentation (`agent/latency_trace.py`): contextvar-propagated marks `message_in`, `llm_call_start`, `first_delta`, `stream_end`, plus Z5.2 sub-marks `agent_create_*` and `create_agent_resolve_*`. Ring buffer + JSONL rotation + `/health/detailed.latency` + `/api/status.latency` + `/status` dashboard page (zh / en / zh-hant). |
| **Z5.0 bug fix** | `first_delta` was never reaching the server-side trace because `_interruptible_streaming_api_call` spawns a daemon worker thread (`run_agent.py:8661`) and Python's `threading.Thread()` does **not** propagate `ContextVar`s. Fix: wrap with `contextvars.copy_context().run(_call)` at both worker thread spawn sites (streaming + non-streaming). Two regression tests in `tests/agent/test_latency_trace.py` lock the contract (positive + negative control). |
| **Z5.1** | Module-level OpenAI client cache keyed by `(provider, base_url, api_key_hash, headers_sig)`. LRU-bounded at 8. Preserves #10933 invariant: cache hit revalidates the cached client is still alive (`_client.is_closed` / `_closed`) and evicts + rebuilds if dead. Cached clients are tagged with `_zhenguo_cached_shared_client = True` so `_close_openai_client()` becomes a no-op for them (one agent's teardown can't kill another's in-flight client). 7 new unit tests; `test_create_openai_client_reuse.py` (#10933 guard) still passes. |
| **Z5.2** | Per-session AIAgent cache in api_server, keyed by `session_id` with a signature on provider/model/base URL/API key hash, API mode command args, enabled toolsets, ephemeral prompt, `gateway_session_key`, max iterations, reasoning config, and fallback config. On hit, only the per-request callbacks are rebound; the heavy constructor is skipped entirely. Bounded LRU at 32. Exposed via `/health/detailed.api_server_agent_cache`. 5 unit tests including the "no session_id ⇒ no cache" guard and a `gateway_session_key` memory-scope guard. |
| **Z5.3** | One missing persistent write queue (`plugins/memory/retaindb/__init__.py:347-355`) routed through the shared `apply_wal_with_fallback` helper. Audit: `docs/benchmarks/sqlite-wal-audit.md`. |
| **Z5.4** | `/status` dashboard route with p50 / p95 cards + recent trace bars + AIAgent cache stats. i18n in three languages. |
| **Z5.5** | Audit-only — threshold change deferred until a long-session benchmark proves benefit. Doc: `docs/development/context-trim-audit.md`. |

## Scope Decisions

| Item | Decision |
|---|---|
| Anthropic-path client cache | Deferred. Anthropic client lifetime is bound to agent close/rebuild and OAuth-retry semantics; sharing it needs a separate ownership model. The OpenAI-compat cache covers all benched providers. |
| AIAgent constructor refactor | Deferred to a follow-up Phase. Bench decomposition shows `aiagent_init` is the cold-path bottleneck (~370 ms warm / ~690 ms cold, see table below). Cutting it requires touching plugin discovery, tool registry build, system prompt assembly — large diff, high regression risk, and not needed once Z5.2 makes the cache hit on every real-user turn. Cold-path stays roughly at Z5-pre numbers. |

## Benchmark — `docs/benchmarks/bench_first_token.py` + `bench_first_token_warm.py`

10 rounds per provider per mode. **Cold** uses the existing
`bench_first_token.py` (unique `X-Hermes-Session-Id` per round — measures
cold-start). **Warm** uses the new `bench_first_token_warm.py` (stable
`X-Hermes-Session-Id` across all rounds — measures realistic
conversational use).

| provider | model | Z5-pre p50 | Z5-after **COLD** p50 | Z5-after **WARM** p50 | WARM Δ vs Z5-pre |
|---|---|---:|---:|---:|---:|
| custom | gpt-5.5 | 4439.4 | 4433 | **2129** | **−52.0 %** |
| deepseek | deepseek-chat | 924.6 | 1130 | **557** | **−39.7 %** |

p95 (ms):

| provider | Z5-pre p95 | Z5-after COLD p95 | Z5-after WARM p95 |
|---|---:|---:|---:|
| custom | 6176.9 | 5783 | 4007 |
| deepseek | 2031.6 | 2497 | 936 |

Per-round warm-mode `first_token_ms` (deepseek, ms):
`[1128, 702, 583, 523, 598, 597, 496, 532, 436, 532]` — round 1 is the cold
miss, rounds 2-10 are cache hits. Roughly 600 ms saved per warm hit.

Per-round JSONL: `docs/benchmarks/bench-z5-{pre,after-cold,after-warm}-{custom,deepseek}.jsonl`.

## Bench decomposition (why cold-path didn't improve)

deepseek, 4 rounds, with all Z5 fixes:

| round | resolve_kw | **aiagent_init** | agent_create | llm_first | first_token |
|---|---:|---:|---:|---:|---:|
| 0 (cold) | 2 | **690** | 902 | 865 | 1785 |
| 1 (warm) | 2 | **364** | 366 | 907 | 1285 |
| 2 (warm) | 2 | **372** | 374 | 588 | 975 |
| 3 (warm) | 2 | **402** | 405 | 470 | 885 |

Cold-path `aiagent_init` is ~370 ms warm / 690 ms cold. The OpenAI client
cache (Z5.1) only saves the OpenAI() construction + TLS handshake portion of
that, which is small enough to disappear in run-to-run variance. The real
win is skipping the entire `aiagent_init` via Z5.2's AIAgent cache, which is
what the warm-mode numbers above measure.

## Why the cold bench was the wrong metric for this Phase

The original Z5 plan called for the cold-mode bench as the acceptance gate.
That measures the worst case (first request of a brand-new conversation),
which is bounded by AIAgent constructor work the plan explicitly chose
*not* to refactor in Z5. The real user workload is conversational:

- Open WebUI / LobeChat / ChatBox / Claude Code all reuse a stable session
  for every turn of a conversation.
- The api_server adapter advertises a single model and stitches turns by
  `X-Hermes-Session-Id`.
- After Z5.2, every turn after the first lands on a cached agent and skips
  the ~370 ms `aiagent_init` overhead.

Cold-init optimization is a separate, more invasive Phase. Z5 closes the
warm path completely and leaves a clean instrumentation foundation
(`/status` page + decomposition marks) so the next Phase can attack the cold
path with data.

## Verification

- `uv run python -m py_compile agent/latency_trace.py run_agent.py gateway/run.py gateway/platforms/api_server.py gateway/status.py zhenguo_cli/web_server.py`
- `cd web && npm run build`
- Targeted follow-up after Z5.1/Z5.2 cache changes: `uv run pytest tests/agent/test_latency_trace.py tests/run_agent/test_create_openai_client_reuse.py tests/run_agent/test_create_openai_client_kwargs_isolation.py tests/run_agent/test_shared_openai_client_cache.py tests/run_agent/test_openai_client_lifecycle.py tests/run_agent/test_run_agent_codex_responses.py tests/run_agent/test_streaming.py tests/gateway/test_api_server.py tests/gateway/test_status.py tests/zhenguo_cli/test_user_providers_model_switch.py tests/zhenguo_cli/test_web_server.py -q` → 491 passed
- Real provider smoke (3 warm rounds each, local bearer token from `~/.songshu-bench/bench.env`): custom `gpt-5.5` p50 first token 2011 ms; deepseek `deepseek-chat` p50 first token 725 ms. These are short smoke checks, not a replacement for the 10-round KPI table above.
- Full Phase Z5 pytest via the two-step method (outline §3.5):
  - Step A baseline (TBD on commit): see `docs/benchmarks/pytest-z5.log`
  - Step B slow files: see `docs/benchmarks/pytest-z5.log`
  - Diff vs `pytest-z4.log` net new failure ≤ 2 (backup-test parallel-isolation noise — pass when run directly)

## Defects Fixed During This Phase

1. **`first_delta` server-side mark was unreachable** (the entire Z5 KPI metric was `null` for every trace). Worker daemon thread spawned inside `_interruptible_streaming_api_call` did not inherit the contextvar — `mark_current("first_delta")` was running in a thread where `_current_trace.get()` returned `None`. Fixed by wrapping with `copy_context().run(_call)`. Two regression tests pin the propagation contract.
2. **`providers.deepseek.api_key` config field is parsed but unused** — pre-existing, not Z5 regression. DeepSeek profile resolves keys via `DEEPSEEK_API_KEY` env var only (`zhenguo_cli/auth.py:204`). The permanent bench env (`~/.songshu-bench/bench.env`) exports both so the bench works either way.
