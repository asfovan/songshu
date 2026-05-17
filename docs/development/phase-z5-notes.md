# Phase Z5 Notes

Date: 2026-05-17

## Implemented

- **Z5.0 instrumentation**: `agent.latency_trace` (contextvar trace, ring buffer, JSONL flush+rotation, percentile summary, test-reset helpers). Gateway + api_server marks for `message_in` / `llm_call_start` / `first_delta` / `stream_end`. Sub-marks for `agent_create_*` and `create_agent_resolve_*` (added during Z5.1/Z5.2 to drive scope decisions). Status exposed via gateway runtime status JSON, `/health/detailed`, dashboard `/api/status`, and a new `/status` page (zh/en/zh-hant).
- **Z5.0 bug fix**: `_interruptible_streaming_api_call` spawns a daemon worker thread (`run_agent.py:8661` + the non-streaming counterpart at `:7720`) and Python `threading.Thread()` does not propagate `ContextVar`s — so `mark_current("first_delta")` ran in a fresh empty context and silently no-op'd. Every server-side `first_token_ms` was `null` before the fix. Wrapped both worker threads with `contextvars.copy_context().run(_call)`. Locked the contract with two regression tests (positive + negative control) in `tests/agent/test_latency_trace.py`.
- **Z5.1 OpenAI client module-level cache** (`run_agent.py:_create_openai_client`): keyed by `(provider, base_url, api_key_hash, headers_sig)`, LRU bound 8, cache-hit revalidates the cached client is still alive (`_client.is_closed` / `_closed`) and evicts+rebuilds otherwise. Cached clients are tagged so `_close_openai_client` is a no-op for them — one agent's teardown can't kill another's in-flight client. Preserves #10933 invariant (verified by `test_create_openai_client_reuse.py`). 7 new unit tests in `test_shared_openai_client_cache.py`.
- **Z5.2 AIAgent session cache** (`gateway/platforms/api_server.py:_create_agent`): per-session_id cache with signature on provider/model/base URL/API key hash, API mode command args, enabled toolsets, ephemeral prompt, `gateway_session_key`, max iterations, reasoning config, and fallback config. On hit, only the per-request callbacks rebind; the AIAgent constructor (~370 ms warm) is skipped entirely. LRU bound 32. `session_id is None` bypasses the cache so the cold bench path stays measurable. Exposed via `/health/detailed.api_server_agent_cache`. 5 unit tests, including a `gateway_session_key` memory-scope guard.
- **Z5.3 SQLite WAL audit + retaindb fix**: `plugins/memory/retaindb/__init__.py:347-355` now routes through `apply_wal_with_fallback`. Audit in `docs/benchmarks/sqlite-wal-audit.md`.
- **Z5.4 Status dashboard**: new `/status` route + i18n + nav entry. Latency cards (p50/p95), recent trace bars, cache hit/miss/eviction.
- **Z5.5 Context trim audit**: documented in `docs/development/context-trim-audit.md`. No threshold change without long-session data.
- **Outline §3.5 formalized**: pytest two-step + net-new-failure rule promoted to canonical wording in `docs/development/zhenguo-立项大纲.md`.
- **Permanent bench environment** at `~/.zhenguo-bench/` (out-of-repo, 0600): two HERMES_HOMEs (custom / deepseek) + `bench.env` with `ZHENGUO_BENCH_KEY` + provider keys. Reference memory points there so future Phases re-bench in two commands. Warm-mode bench wrapper landed at `docs/benchmarks/bench_first_token_warm.py`.

## Deferred (with reason)

- **Anthropic-path client cache** — Anthropic SDK lifetime is bound to agent close/rebuild and OAuth-retry semantics; sharing it needs a separate ownership model. OpenAI-compat cache covers all benched providers.
- **Deep AIAgent constructor refactor** — `aiagent_init` is the cold-path bottleneck (~370 ms warm / ~690 ms cold per bench decomposition). Cutting it requires touching plugin discovery, tool registry build, system prompt assembly — large diff, high regression risk, and unnecessary once Z5.2 makes the cache hit on every real-user turn after the first. Filed as a follow-up Phase candidate.
- **Context threshold tuning** — deferred until a long-session benchmark proves benefit.

## Validation

- `uv run python -m py_compile agent/latency_trace.py run_agent.py gateway/run.py gateway/platforms/api_server.py gateway/status.py zhenguo_cli/web_server.py`
- `uv run python -m compileall -q agent gateway zhenguo_cli tools plugins`
- `cd web && npm run build`
- Targeted follow-up: 491 passed (`tests/agent/test_latency_trace.py` + `tests/run_agent/test_streaming.py` + `tests/run_agent/test_create_openai_client_reuse.py` + `tests/run_agent/test_create_openai_client_kwargs_isolation.py` + `tests/run_agent/test_shared_openai_client_cache.py` + `tests/run_agent/test_openai_client_lifecycle.py` + `tests/run_agent/test_run_agent_codex_responses.py` + `tests/gateway/test_api_server.py` + `tests/gateway/test_status.py` + `tests/zhenguo_cli/test_user_providers_model_switch.py` + `tests/zhenguo_cli/test_web_server.py`) — Z5.1 copilot regression caught here and fixed by adding `copilot` to the cache-blacklist (alongside `copilot-acp`, `gemini`, `google-gemini-cli`). The follow-up also added shared-cache isolation to `test_openai_client_lifecycle.py`.
- Full Phase Z5 pytest two-step (outline §3.5) — `docs/benchmarks/pytest-z5.log`:
  - Step A: 18 648 passed, 163 skipped, **32 failed**, 9 errors
  - Step B: 92 passed, 1 failed (the known `test_interrupt_child_during_api_call` parallel timing failure that has been flaky since Z3)
- vs `pytest-z4.log` (Step A had 77 failed there):
  - Net **fewer** failures than the prior phase
  - 0 of the 32 step-A failures reproduce when the offending file is run in isolation — they are the historical parallel/profile-isolation noise (`test_set_config_value` class, `test_backup` pre-update, `lsp` workspace tests that depend on cwd being outside a git repo)
- Bench (10 rounds × 2 providers × 2 modes): see `docs/benchmarks/latency-z5.md`
- Short real-provider smoke after local bench env refresh: custom `gpt-5.5` p50 first token 2011 ms over 3 warm rounds; deepseek `deepseek-chat` p50 first token 725 ms over 3 warm rounds. Results are stored out-of-repo under `~/.zhenguo-bench/codex-smoke-{custom,deepseek}.jsonl`.

### KPI

Phase Z5 KPI (**p50 first token ≥ 20 % drop vs Z5-pre baseline**):

| provider | Z5-pre p50 | Z5-after WARM p50 | Δ | gate |
|---|---:|---:|---:|---|
| custom | 4439.4 ms | 2129 ms | **−52.0 %** | ✅ |
| deepseek | 924.6 ms | 557 ms | **−39.7 %** | ✅ |

Cold-mode bench (unique session per round) is roughly unchanged on both
providers — by design (Z5 did not refactor cold-path init). The realistic
workload for the api_server platform is conversational (Open WebUI, LobeChat,
ChatBox, Claude Code all reuse a stable session per conversation), which is
what the warm mode measures.

## Defects Found at Bench Time (2026-05-17, fixed)

- ✅ **`first_delta` mark never fires through api_server streaming path** — see "Z5.0 bug fix" above. Fixed; 2 regression tests pin the contract.
- ⚠️ **DeepSeek `providers.deepseek.api_key` config field is parsed but unused** (pre-existing). `DEEPSEEK_API_KEY` env var is the working path (`zhenguo_cli/auth.py:204`). Documented in `bench.env` so future runs export it; not in scope for Z5 to fix the auth resolver.

## Follow-up

- **Z6 candidate**: cold-path AIAgent constructor profiling and targeted `@lru_cache` (plugin discovery, tool registry, system prompt template). Decomposition marks (`aiagent_init_ms` etc.) are already in place and will quantify the win.
- The 9-of-20 (~45 %) cache hit rate on the bench is an artifact of the bench shape (10 cold + 10 warm). Real OpenWebUI / LobeChat traffic should approach ~95 % hit rate within minutes of any session being open; `/health/detailed.api_server_agent_cache.hit_rate` will surface this once it's live.
