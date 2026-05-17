# Context Trim Audit — Phase Z5

Date: 2026-05-17

## Current Policy

| Component | Trigger / budget | Notes |
|---|---|---|
| `agent/context_engine.py` | Base default `threshold_percent = 0.75`, `protect_first_n = 3`, `protect_last_n = 6` | Abstract defaults for engines. |
| `agent/context_compressor.py` | Built-in compressor default `threshold_percent = 0.50` | Effective threshold is `max(context_length * 0.50, MINIMUM_CONTEXT_LENGTH)`. |
| `agent/context_compressor.py` | `protect_first_n = 3`, `protect_last_n = 20`, `summary_target_ratio = 0.20` | Keeps system prompt plus head context, and a larger tail for recent turns. |
| `agent/context_compressor.py` | Tail budget = `threshold_tokens * summary_target_ratio`; summary cap = `min(context_length * 0.05, _SUMMARY_TOKENS_CEILING)` | Scales with model context length. |
| `gateway/run.py` hygiene path | 85% safety threshold before forced hygiene compression | This is intentionally later than the compressor's own 50% trigger. |

## Boundary Guarantees

- System prompt is implicitly protected.
- First non-system head messages are preserved.
- Recent tail messages are preserved by token budget and hard minimum.
- Tool call/result boundaries are aligned before compression.
- The most recent user message is forced into the live tail.
- Anti-thrashing skips repeated ineffective compression runs after two low-savings passes.

## Decision

No threshold change was made in Z5.

Reasoning:

- Z4 already reduced the default prompt body substantially, so lowering the 50% compressor threshold without a long-session benchmark risks extra summary calls with little first-token gain.
- The gateway hygiene threshold is a safety net, not the primary trim policy.
- Existing invariants protect the most important context surfaces; a threshold-only change would mostly alter when summaries are generated, not what is protected.

Follow-up benchmark candidate:

```bash
uv run pytest tests/agent/test_context_compressor.py tests/gateway/test_session_hygiene.py -q
```

For a future tuning pass, construct a session above 32k tokens and compare first-token p50 before and after threshold changes. Merge only if p50 improves by at least 50 ms without increasing compression failures.
