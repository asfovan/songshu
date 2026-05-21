"""Lightweight end-to-end latency tracing for gateway/API turns."""

from __future__ import annotations

import contextvars
import json
import logging
import os
import threading
import time
import uuid
from collections import deque
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from zhenguo_constants import get_songshu_home


logger = logging.getLogger(__name__)

_MAX_RECENT = 256
_MAX_DISK_BYTES = 10 * 1024 * 1024
_FLUSH_EVERY = 100
_FLUSH_INTERVAL_SECS = 60.0

_current_trace: contextvars.ContextVar["LatencyTrace | None"] = contextvars.ContextVar(
    "zhenguo_latency_trace",
    default=None,
)
_recent_traces: deque[dict[str, Any]] = deque(maxlen=_MAX_RECENT)
_pending_disk: list[dict[str, Any]] = []
_last_flush_monotonic = time.monotonic()
_lock = threading.RLock()


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _ms_between(start_ns: Optional[int], end_ns: Optional[int]) -> Optional[float]:
    if start_ns is None or end_ns is None:
        return None
    return round(max(0, end_ns - start_ns) / 1_000_000.0, 3)


def _percentile(values: list[float], pct: float) -> Optional[float]:
    if not values:
        return None
    values = sorted(values)
    if len(values) == 1:
        return round(values[0], 3)
    rank = (len(values) - 1) * pct
    lower = int(rank)
    upper = min(lower + 1, len(values) - 1)
    weight = rank - lower
    return round(values[lower] * (1 - weight) + values[upper] * weight, 3)


def _trace_path() -> Path:
    return get_songshu_home() / "latency-trace.jsonl"


def _rotate_if_needed(path: Path) -> None:
    try:
        if not path.exists() or path.stat().st_size < _MAX_DISK_BYTES:
            return
        rotated = path.with_suffix(path.suffix + ".1")
        rotated.unlink(missing_ok=True)
        path.replace(rotated)
    except OSError:
        logger.debug("latency trace rotation failed", exc_info=True)


def _append_jsonl(path: Path, records: list[dict[str, Any]]) -> None:
    if not records:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    _rotate_if_needed(path)
    with path.open("a", encoding="utf-8") as fh:
        for record in records:
            fh.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")


class LatencyTrace:
    """Collect monotonic timestamps for one user-visible agent turn."""

    def __init__(
        self,
        *,
        source: str,
        trace_id: Optional[str] = None,
        metadata: Optional[dict[str, Any]] = None,
    ) -> None:
        self.trace_id = trace_id or uuid.uuid4().hex[:16]
        self.source = source
        self.metadata: dict[str, Any] = dict(metadata or {})
        self._events_ns: dict[str, int] = {}
        self._finalized = False

    def mark(
        self,
        label: str,
        now_ns: Optional[int] = None,
        *,
        overwrite: bool = False,
    ) -> None:
        if not label:
            return
        if not overwrite and label in self._events_ns:
            return
        self._events_ns[label] = int(now_ns if now_ns is not None else time.monotonic_ns())

    def update_metadata(self, **metadata: Any) -> None:
        for key, value in metadata.items():
            if value is not None:
                self.metadata[key] = value

    def finalize(
        self,
        *,
        status: str = "ok",
        error: Optional[str] = None,
        now_ns: Optional[int] = None,
    ) -> dict[str, Any]:
        if self._finalized:
            return self.to_record(status=status, error=error)
        self.mark("stream_end", now_ns, overwrite=False)
        record = self.to_record(status=status, error=error)
        self._finalized = True
        _record_finalized_trace(record)
        return record

    def to_record(
        self,
        *,
        status: str = "ok",
        error: Optional[str] = None,
    ) -> dict[str, Any]:
        message_in = self._events_ns.get("message_in")
        llm_start = self._events_ns.get("llm_call_start")
        first_delta = self._events_ns.get("first_delta")
        stream_end = self._events_ns.get("stream_end")
        events_ms: dict[str, Optional[float]] = {}
        if message_in is not None:
            for label, ns in self._events_ns.items():
                events_ms[label] = _ms_between(message_in, ns)

        agent_create_start = self._events_ns.get("agent_create_start")
        agent_create_end = self._events_ns.get("agent_create_end")
        resolve_start = self._events_ns.get("create_agent_resolve_start")
        resolve_end = self._events_ns.get("create_agent_resolve_end")
        durations = {
            "queue_to_llm_ms": _ms_between(message_in, llm_start),
            "first_token_ms": _ms_between(message_in, first_delta),
            "llm_first_token_ms": _ms_between(llm_start, first_delta),
            "total_ms": _ms_between(message_in, stream_end),
            "llm_total_ms": _ms_between(llm_start, stream_end),
            "pre_agent_ms": _ms_between(message_in, agent_create_start),
            "agent_create_ms": _ms_between(agent_create_start, agent_create_end),
            "agent_to_llm_ms": _ms_between(agent_create_end, llm_start),
            "resolve_kwargs_ms": _ms_between(resolve_start, resolve_end),
            "aiagent_init_ms": _ms_between(resolve_end, agent_create_end),
        }
        record: dict[str, Any] = {
            "trace_id": self.trace_id,
            "source": self.source,
            "status": status,
            "created_at": _utc_now_iso(),
            "metadata": dict(self.metadata),
            "events_ms": events_ms,
            "durations_ms": durations,
        }
        if error:
            record["error"] = str(error)[:500]
        return record


def set_current_trace(trace: Optional[LatencyTrace]) -> contextvars.Token:
    return _current_trace.set(trace)


def reset_current_trace(token: contextvars.Token) -> None:
    _current_trace.reset(token)


def get_current_trace() -> Optional[LatencyTrace]:
    return _current_trace.get()


def mark_current(label: str, now_ns: Optional[int] = None) -> None:
    trace = _current_trace.get()
    if trace is not None:
        trace.mark(label, now_ns)


def update_current_metadata(**metadata: Any) -> None:
    trace = _current_trace.get()
    if trace is not None:
        trace.update_metadata(**metadata)


def _record_finalized_trace(record: dict[str, Any]) -> None:
    global _last_flush_monotonic
    with _lock:
        _recent_traces.append(record)
        _pending_disk.append(record)
        should_flush = (
            len(_pending_disk) >= _FLUSH_EVERY
            or time.monotonic() - _last_flush_monotonic >= _FLUSH_INTERVAL_SECS
            or os.getenv("SONGSHU_LATENCY_TRACE_FLUSH_EACH", "0").strip().lower()
            in {"1", "true", "yes"}
        )
    logger.info("latency_trace %s", json.dumps(record, ensure_ascii=True, sort_keys=True))
    if should_flush:
        flush_to_disk()


def flush_to_disk(*, force: bool = False) -> None:
    """Flush pending trace records to ``~/.songshu/latency-trace.jsonl``."""
    global _last_flush_monotonic
    with _lock:
        if not force and not _pending_disk:
            return
        records = list(_pending_disk)
        _pending_disk.clear()
        _last_flush_monotonic = time.monotonic()
    try:
        _append_jsonl(_trace_path(), records)
    except OSError:
        logger.debug("latency trace disk flush failed", exc_info=True)


def _summarize(records: list[dict[str, Any]]) -> dict[str, Any]:
    first_token = [
        float(v)
        for r in records
        for v in [((r.get("durations_ms") or {}).get("first_token_ms"))]
        if isinstance(v, (int, float))
    ]
    total = [
        float(v)
        for r in records
        for v in [((r.get("durations_ms") or {}).get("total_ms"))]
        if isinstance(v, (int, float))
    ]
    llm_first = [
        float(v)
        for r in records
        for v in [((r.get("durations_ms") or {}).get("llm_first_token_ms"))]
        if isinstance(v, (int, float))
    ]
    last_trace_at = records[-1].get("created_at") if records else None
    return {
        "samples": len(records),
        "recent_p50_ms": _percentile(first_token, 0.50),
        "recent_p95_ms": _percentile(first_token, 0.95),
        "total_p50_ms": _percentile(total, 0.50),
        "total_p95_ms": _percentile(total, 0.95),
        "llm_first_token_p50_ms": _percentile(llm_first, 0.50),
        "llm_first_token_p95_ms": _percentile(llm_first, 0.95),
        "last_trace_at": last_trace_at,
    }


def get_latency_status(*, include_samples: bool = True) -> dict[str, Any]:
    with _lock:
        records = list(_recent_traces)
    status = _summarize(records)
    if include_samples:
        status["recent"] = records[-30:]
    return status


def read_latency_status_from_disk(*, limit: int = _MAX_RECENT) -> dict[str, Any]:
    path = _trace_path()
    records: list[dict[str, Any]] = []
    try:
        raw_lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        raw_lines = []
    for line in raw_lines[-limit:]:
        try:
            data = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(data, dict):
            records.append(data)
    status = _summarize(records)
    status["recent"] = records[-30:]
    return status


def reset_latency_traces_for_tests() -> None:
    global _last_flush_monotonic
    with _lock:
        _recent_traces.clear()
        _pending_disk.clear()
        _last_flush_monotonic = time.monotonic()
