import contextvars
import threading

from agent.latency_trace import (
    LatencyTrace,
    flush_to_disk,
    get_current_trace,
    get_latency_status,
    mark_current,
    read_latency_status_from_disk,
    reset_current_trace,
    reset_latency_traces_for_tests,
    set_current_trace,
)


def test_latency_trace_records_stage_durations():
    reset_latency_traces_for_tests()
    base = 1_000_000_000
    trace = LatencyTrace(source="test", trace_id="trace-1", metadata={"model": "unit"})

    trace.mark("message_in", base)
    trace.mark("llm_call_start", base + 10_000_000)
    trace.mark("first_delta", base + 25_000_000)
    record = trace.finalize(now_ns=base + 40_000_000)

    assert record["durations_ms"]["queue_to_llm_ms"] == 10.0
    assert record["durations_ms"]["first_token_ms"] == 25.0
    assert record["durations_ms"]["llm_first_token_ms"] == 15.0
    assert record["durations_ms"]["total_ms"] == 40.0

    status = get_latency_status()
    assert status["samples"] == 1
    assert status["recent_p50_ms"] == 25.0
    assert status["total_p95_ms"] == 40.0
    assert status["recent"][0]["trace_id"] == "trace-1"


def test_latency_trace_flushes_and_reads_jsonl():
    reset_latency_traces_for_tests()
    base = 2_000_000_000
    trace = LatencyTrace(source="disk", trace_id="trace-disk")
    trace.mark("message_in", base)
    trace.mark("first_delta", base + 5_000_000)
    trace.finalize(now_ns=base + 7_000_000)

    flush_to_disk(force=True)

    status = read_latency_status_from_disk()
    assert status["samples"] == 1
    assert status["recent_p50_ms"] == 5.0
    assert status["recent"][0]["trace_id"] == "trace-disk"


def test_mark_current_propagates_into_worker_thread_via_copy_context():
    """Regression: threading.Thread() does NOT inherit contextvars by default.
    The streaming hot path (run_agent.py _interruptible_streaming_api_call)
    must wrap worker threads with copy_context().run so first_delta marks
    written inside the inner thread land on the asyncio-side trace.
    See docs/development/phase-z5-notes.md "Defects Found at Bench Time".
    """
    trace = LatencyTrace(source="worker-thread-test", trace_id="worker-trace")
    token = set_current_trace(trace)
    try:
        ctx = contextvars.copy_context()

        def _worker_marks_first_delta() -> None:
            assert get_current_trace() is trace
            mark_current("first_delta")

        t = threading.Thread(target=ctx.run, args=(_worker_marks_first_delta,), daemon=True)
        t.start()
        t.join(timeout=2)
        assert not t.is_alive()
    finally:
        reset_current_trace(token)

    assert "first_delta" in trace._events_ns


def test_mark_current_lost_in_raw_worker_thread_without_copy_context():
    """Negative control: plain threading.Thread(target=fn) starts in a
    fresh context, so mark_current() inside is a no-op. This pins down
    why the regression above mattered."""
    trace = LatencyTrace(source="raw-thread-test", trace_id="raw-thread")
    token = set_current_trace(trace)
    try:
        def _worker_tries_to_mark() -> None:
            mark_current("first_delta")

        t = threading.Thread(target=_worker_tries_to_mark, daemon=True)
        t.start()
        t.join(timeout=2)
    finally:
        reset_current_trace(token)

    assert "first_delta" not in trace._events_ns
