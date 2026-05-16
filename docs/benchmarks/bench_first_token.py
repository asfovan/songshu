#!/usr/bin/env python3
"""Measure first-token latency through the Hermes OpenAI-compatible API server."""

from __future__ import annotations

import argparse
import json
import statistics
import time
import uuid
from typing import Any

import httpx


PROMPT = "用一句话总结快速排序的核心思想。"


def percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    rank = (len(ordered) - 1) * pct
    lower = int(rank)
    upper = min(lower + 1, len(ordered) - 1)
    weight = rank - lower
    return ordered[lower] * (1 - weight) + ordered[upper] * weight


def is_content_delta(payload: Any) -> bool:
    if not isinstance(payload, dict):
        return False
    choices = payload.get("choices")
    if not isinstance(choices, list) or not choices:
        return False
    delta = choices[0].get("delta")
    if not isinstance(delta, dict):
        return False
    for key in ("content", "reasoning_content"):
        value = delta.get(key)
        if isinstance(value, str) and value:
            return True
    return False


def run_once(
    *,
    client: httpx.Client,
    url: str,
    api_key: str,
    provider: str,
    model: str,
    round_index: int,
) -> dict[str, float | str | int]:
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "X-Hermes-Session-Id": f"z0-{provider}-{round_index}-{uuid.uuid4().hex}",
    }
    body = {
        "model": model,
        "stream": True,
        "messages": [{"role": "user", "content": PROMPT}],
    }

    first_delta_at: float | None = None
    started_at = time.perf_counter()
    with client.stream("POST", url, headers=headers, json=body) as response:
        response.raise_for_status()
        for line in response.iter_lines():
            if not line or not line.startswith("data:"):
                continue
            data = line.removeprefix("data:").strip()
            if not data or data == "[DONE]":
                continue
            try:
                payload = json.loads(data)
            except json.JSONDecodeError:
                continue
            if first_delta_at is None and is_content_delta(payload):
                first_delta_at = time.perf_counter()
    ended_at = time.perf_counter()

    if first_delta_at is None:
        raise RuntimeError(f"round {round_index}: stream ended without a delta")

    return {
        "round": round_index,
        "provider": provider,
        "model": model,
        "first_token_ms": (first_delta_at - started_at) * 1000,
        "total_ms": (ended_at - started_at) * 1000,
    }


def summarize(provider: str, model: str, rows: list[dict[str, float | str | int]]) -> dict[str, Any]:
    first = [float(row["first_token_ms"]) for row in rows]
    total = [float(row["total_ms"]) for row in rows]
    return {
        "provider": provider,
        "model": model,
        "rounds": len(rows),
        "prompt": PROMPT,
        "p50_first_token_ms": statistics.median(first),
        "p95_first_token_ms": percentile(first, 0.95),
        "p50_total_ms": statistics.median(total),
        "p95_total_ms": percentile(total, 0.95),
        "rows": rows,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:8642/v1")
    parser.add_argument("--api-key", required=True)
    parser.add_argument("--provider", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--rounds", type=int, default=10)
    parser.add_argument("--timeout", type=float, default=180.0)
    args = parser.parse_args()

    url = args.base_url.rstrip("/") + "/chat/completions"
    rows = []
    with httpx.Client(timeout=args.timeout) as client:
        for idx in range(1, args.rounds + 1):
            row = run_once(
                client=client,
                url=url,
                api_key=args.api_key,
                provider=args.provider,
                model=args.model,
                round_index=idx,
            )
            rows.append(row)
            print(json.dumps(row, ensure_ascii=False), flush=True)

    print(json.dumps(summarize(args.provider, args.model, rows), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
