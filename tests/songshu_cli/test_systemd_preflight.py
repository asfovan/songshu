"""Tests for ``preflight_user_systemd`` socket probing and WSL hinting."""

from __future__ import annotations

import os
import socket
import threading

import pytest

import songshu_cli._systemd as systemd_utils


@pytest.fixture
def fake_runtime_dir(monkeypatch, tmp_path):
    """Point XDG_RUNTIME_DIR at a clean tmpdir so socket probes are hermetic."""
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path))
    return tmp_path


def _make_listening_socket(path):
    """Create a listening AF_UNIX socket at ``path`` and return it.

    Caller is responsible for closing the socket.
    """
    sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    sock.bind(str(path))
    sock.listen(1)
    return sock


def _make_dead_socket_file(path):
    """Create a path that exists as a file (not a real socket) so connect fails."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("")


def test_probe_returns_no_socket_when_files_missing(fake_runtime_dir):
    ready, reason = systemd_utils._probe_user_systemd_socket()
    assert ready is False
    assert reason == "no-socket"


def test_probe_returns_ok_when_bus_socket_is_listening(fake_runtime_dir):
    bus_path = fake_runtime_dir / "bus"
    sock = _make_listening_socket(bus_path)
    try:
        ready, reason = systemd_utils._probe_user_systemd_socket()
    finally:
        sock.close()
    assert ready is True
    assert reason == "ok"


def test_probe_returns_ok_when_private_socket_is_listening(fake_runtime_dir):
    private_path = fake_runtime_dir / "systemd" / "private"
    private_path.parent.mkdir(parents=True, exist_ok=True)
    sock = _make_listening_socket(private_path)
    try:
        ready, reason = systemd_utils._probe_user_systemd_socket()
    finally:
        sock.close()
    assert ready is True
    assert reason == "ok"


def test_probe_returns_connect_failed_for_dead_socket(fake_runtime_dir):
    # File exists at the expected path, but nothing is listening — mimics a
    # stale socket left behind by a crashed systemd --user.
    _make_dead_socket_file(fake_runtime_dir / "bus")
    ready, reason = systemd_utils._probe_user_systemd_socket()
    assert ready is False
    assert reason == "connect-failed"


def test_probe_skips_dead_bus_falls_back_to_live_private(fake_runtime_dir):
    """If bus is stale but the private socket is live, probe should succeed."""
    _make_dead_socket_file(fake_runtime_dir / "bus")
    private_path = fake_runtime_dir / "systemd" / "private"
    private_path.parent.mkdir(parents=True, exist_ok=True)
    sock = _make_listening_socket(private_path)
    try:
        ready, reason = systemd_utils._probe_user_systemd_socket()
    finally:
        sock.close()
    assert ready is True
    assert reason == "ok"


def test_format_failure_emits_namespace_hint_on_wsl(monkeypatch):
    monkeypatch.setattr("songshu_constants.is_wsl", lambda: True)
    monkeypatch.setattr(systemd_utils, "_find_user_systemd_pid", lambda: 4242)
    reason, fix_hint = systemd_utils._format_linger_enabled_failure("no-socket")
    assert "mount namespace" in fix_hint
    assert "nsenter" in fix_hint
    assert "4242" in fix_hint
    # Must NOT recommend `systemctl start user@UID.service` — that's the wrong
    # advice for the WSL namespace case and was the original misleading hint.
    assert f"systemctl start user@{os.getuid()}.service" not in fix_hint
    assert "linger is enabled" in reason


def test_format_failure_keeps_classic_hint_off_wsl(monkeypatch):
    monkeypatch.setattr("songshu_constants.is_wsl", lambda: False)
    reason, fix_hint = systemd_utils._format_linger_enabled_failure("no-socket")
    assert f"systemctl start user@{os.getuid()}.service" in fix_hint
    assert "mount namespace" not in fix_hint
    assert "nsenter" not in fix_hint


def test_format_failure_for_connect_failed_recommends_restart(monkeypatch):
    # Same hint regardless of WSL — it's a systemd-state problem, not a ns problem.
    for on_wsl in (True, False):
        monkeypatch.setattr("songshu_constants.is_wsl", lambda v=on_wsl: v)
        reason, fix_hint = systemd_utils._format_linger_enabled_failure("connect-failed")
        assert "not accepting connections" in reason
        assert "daemon-reexec" in fix_hint
        assert f"user@{os.getuid()}.service" in fix_hint


def test_probe_does_not_hang_on_slow_socket(fake_runtime_dir):
    """A socket that accepts the connect but never responds should still
    classify as 'ok' — we only probe reachability, not protocol liveness.
    Verifies the connect() timeout doesn't trip on a healthy-but-idle peer.
    """
    bus_path = fake_runtime_dir / "bus"
    sock = _make_listening_socket(bus_path)
    accepted: list = []

    def _accept_loop():
        try:
            conn, _ = sock.accept()
            accepted.append(conn)
        except OSError:
            pass

    thread = threading.Thread(target=_accept_loop, daemon=True)
    thread.start()
    try:
        ready, reason = systemd_utils._probe_user_systemd_socket(timeout=1.0)
    finally:
        sock.close()
        for conn in accepted:
            conn.close()
        thread.join(timeout=1.0)
    assert ready is True
    assert reason == "ok"
