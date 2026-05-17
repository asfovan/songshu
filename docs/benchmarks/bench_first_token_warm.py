#!/usr/bin/env python3
"""Same bench as docs/benchmarks/bench_first_token.py but with a STABLE
session_id across all rounds — simulates a real Open WebUI / LobeChat
conversation where the AIAgent cache should hit on every round after the
first."""

import argparse
import json
import statistics
import time
import uuid
import httpx


PROMPT = "用一句话总结快速排序的核心思想。"


def is_content_delta(payload):
    if not isinstance(payload, dict):
        return False
    choices = payload.get("choices")
    if not isinstance(choices, list) or not choices:
        return False
    delta = choices[0].get("delta")
    if not isinstance(delta, dict):
        return False
    for key in ("content", "reasoning_content"):
        v = delta.get(key)
        if isinstance(v, str) and v:
            return True
    return False


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--base-url", required=True)
    p.add_argument("--api-key", required=True)
    p.add_argument("--provider", required=True)
    p.add_argument("--model", required=True)
    p.add_argument("--rounds", type=int, default=10)
    a = p.parse_args()
    session_id = f"warm-{a.provider}-{uuid.uuid4().hex}"
    rows = []
    with httpx.Client(timeout=180.0) as c:
        for i in range(1, a.rounds + 1):
            headers = {
                "Authorization": f"Bearer {a.api_key}",
                "Content-Type": "application/json",
                "X-Hermes-Session-Id": session_id,
            }
            body = {"model": a.model, "stream": True,
                    "messages": [{"role": "user", "content": PROMPT}]}
            first = None
            started = time.perf_counter()
            with c.stream("POST", a.base_url.rstrip("/") + "/chat/completions",
                          headers=headers, json=body) as r:
                r.raise_for_status()
                for line in r.iter_lines():
                    if not line or not line.startswith("data:"):
                        continue
                    data = line.removeprefix("data:").strip()
                    if not data or data == "[DONE]":
                        continue
                    try:
                        payload = json.loads(data)
                    except json.JSONDecodeError:
                        continue
                    if first is None and is_content_delta(payload):
                        first = time.perf_counter()
            end = time.perf_counter()
            if first is None:
                raise RuntimeError(f"round {i}: no delta")
            row = {"round": i, "first_token_ms": (first - started) * 1000,
                   "total_ms": (end - started) * 1000,
                   "session_id": session_id}
            rows.append(row)
            print(json.dumps(row), flush=True)
    ft = [r["first_token_ms"] for r in rows]
    print(json.dumps({"p50_first_token_ms": statistics.median(ft),
                      "min_first_token_ms": min(ft),
                      "max_first_token_ms": max(ft),
                      "rounds": len(rows)}, indent=2))


if __name__ == "__main__":
    raise SystemExit(main())
