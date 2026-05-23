"""Tests for ``preflight_user_systemd`` socket probing and WSL hinting."""

from __future__ import annotations

import os
import socket
import threading
from pathlib import Path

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


_REAL_WSL_MOUNTINFO_STACKED = (
    # Synthetic excerpt modeled on the actual /proc/self/mountinfo of a WSL2 +
    # WSLg session where bus access broke. Mount 541 is the systemd-logind
    # tmpfs (mode=700, uid=1000); mount 316 is the WSLg overlay stacked on
    # top, holding wayland-0 / vscode-ipc sockets. See the diagnosis in
    # docs/development/wsl-runtime-bus.md (if present).
    "118 114 0:64 / /run/user rw,nosuid,nodev,noexec,noatime shared:21 - tmpfs none rw,mode=755\n"
    "541 142 0:92 / /run/user/1000 rw,nosuid,nodev,relatime shared:255 - tmpfs tmpfs rw,size=3276608k,nr_inodes=819152,mode=700,uid=1000,gid=1000\n"
    "316 541 0:93 / /run/user/1000 rw,nosuid,nodev,noexec,relatime shared:322 - tmpfs tmpfs rw,mode=755\n"
)


_REAL_MOUNTINFO_HEALTHY = (
    "118 114 0:64 / /run/user rw,nosuid,nodev,noexec,noatime shared:21 - tmpfs none rw,mode=755\n"
    "541 142 0:92 / /run/user/1000 rw,nosuid,nodev,relatime shared:255 - tmpfs tmpfs rw,size=3276608k,nr_inodes=819152,mode=700,uid=1000,gid=1000\n"
)


def test_detect_stacked_overlay_finds_wslg_stack(monkeypatch):
    """Synthetic /proc/self/mountinfo with two tmpfs at /run/user/1000 → detected."""
    monkeypatch.setattr(systemd_utils, "_read_mountinfo", lambda: _REAL_WSL_MOUNTINFO_STACKED)
    result = systemd_utils.detect_user_runtime_stacked_overlay(uid=1000)
    assert result is not None
    # 316 is stacked on top of 541 (parent_id matches another mount on same point)
    assert result["top_mount_id"] == 316
    assert result["bottom_mount_id"] == 541


def test_detect_stacked_overlay_no_false_positive_when_single_mount(monkeypatch):
    """Healthy single mount at /run/user/1000 → detector returns None."""
    monkeypatch.setattr(systemd_utils, "_read_mountinfo", lambda: _REAL_MOUNTINFO_HEALTHY)
    assert systemd_utils.detect_user_runtime_stacked_overlay(uid=1000) is None


def test_detect_stacked_overlay_empty_mountinfo_returns_none(monkeypatch):
    """Empty / unreadable mountinfo must not crash."""
    monkeypatch.setattr(systemd_utils, "_read_mountinfo", lambda: "")
    assert systemd_utils.detect_user_runtime_stacked_overlay(uid=1000) is None


def test_format_failure_emits_umount_hint_when_overlay_detected(monkeypatch):
    """When the WSLg stack is present, the hint must recommend lazy umount.

    The previous nsenter-based hint was wrong — entering pid 247's namespace
    didn't help because pid 247 itself was in the same shadowed namespace.
    `umount -l` is the actual fix the user verified manually.
    """
    monkeypatch.setattr("songshu_constants.is_wsl", lambda: True)
    monkeypatch.setattr(
        systemd_utils,
        "detect_user_runtime_stacked_overlay",
        lambda uid=None: {"top_mount_id": 316, "bottom_mount_id": 541, "top_devminor": "0:93", "bottom_devminor": "0:92"},
    )
    reason, fix_hint = systemd_utils._format_linger_enabled_failure("no-socket")
    assert "stacked on top" in reason
    assert "umount -l /run/user/" in fix_hint
    assert "WSLg" in fix_hint
    # Must NOT print the obsolete nsenter hint anymore.
    assert "nsenter" not in fix_hint
    assert "mount namespace" not in fix_hint


def test_format_failure_off_wsl_no_overlay_uses_classic_hint(monkeypatch):
    """Linux server (not WSL), no overlay, linger enabled → recommend user@UID."""
    monkeypatch.setattr("songshu_constants.is_wsl", lambda: False)
    monkeypatch.setattr(systemd_utils, "detect_user_runtime_stacked_overlay", lambda uid=None: None)
    reason, fix_hint = systemd_utils._format_linger_enabled_failure("no-socket")
    assert f"systemctl start user@{os.getuid()}.service" in fix_hint
    assert "umount" not in fix_hint
    assert "nsenter" not in fix_hint


def test_format_failure_on_wsl_without_overlay_falls_back_to_generic_wsl_hint(monkeypatch):
    """WSL + no overlay (rare): suggest daemon-reexec / user@.service restart."""
    monkeypatch.setattr("songshu_constants.is_wsl", lambda: True)
    monkeypatch.setattr(systemd_utils, "detect_user_runtime_stacked_overlay", lambda uid=None: None)
    reason, fix_hint = systemd_utils._format_linger_enabled_failure("no-socket")
    assert "daemon-reexec" in fix_hint
    assert "user@" in fix_hint
    # Old nsenter advice must not resurface even in this branch.
    assert "nsenter" not in fix_hint


def test_format_failure_for_connect_failed_recommends_restart(monkeypatch):
    # Same hint regardless of WSL — it's a systemd-state problem, not a ns problem.
    for on_wsl in (True, False):
        monkeypatch.setattr("songshu_constants.is_wsl", lambda v=on_wsl: v)
        reason, fix_hint = systemd_utils._format_linger_enabled_failure("connect-failed")
        assert "not accepting connections" in reason
        assert "daemon-reexec" in fix_hint
        assert f"user@{os.getuid()}.service" in fix_hint


def test_describe_unreachable_returns_none_when_socket_ready(monkeypatch, fake_runtime_dir):
    """When the socket is reachable, the helper must return ``None`` so callers
    can take the normal D-Bus path."""
    bus_path = fake_runtime_dir / "bus"
    sock = _make_listening_socket(bus_path)
    try:
        monkeypatch.setattr(systemd_utils, "get_systemd_linger_status", lambda: (True, ""))
        assert systemd_utils.describe_user_systemd_unreachable() is None
    finally:
        sock.close()


def test_describe_unreachable_wsl_linger_enabled(monkeypatch, fake_runtime_dir):
    """Linger enabled + WSL + WSLg stacked overlay → recommend lazy umount.

    This is the exact scenario where `songshu gateway/dashboard status` used to
    abort with UserSystemdUnavailableError, and where the previous hint
    (`nsenter` into systemd-user's mount namespace) was wrong. The helper
    must now return the correct ``umount -l`` guidance.
    """
    monkeypatch.setattr(systemd_utils, "get_systemd_linger_status", lambda: (True, ""))
    monkeypatch.setattr("songshu_constants.is_wsl", lambda: True)
    monkeypatch.setattr(
        systemd_utils,
        "detect_user_runtime_stacked_overlay",
        lambda uid=None: {"top_mount_id": 316, "bottom_mount_id": 541, "top_devminor": "0:93", "bottom_devminor": "0:92"},
    )
    reason, fix_hint = systemd_utils.describe_user_systemd_unreachable()
    assert "stacked on top" in reason
    assert "umount -l" in fix_hint
    assert "WSLg" in fix_hint


def test_describe_unreachable_linger_disabled(monkeypatch, fake_runtime_dir):
    """Linger disabled → recommend ``loginctl enable-linger``."""
    monkeypatch.setattr(systemd_utils, "get_systemd_linger_status", lambda: (False, ""))
    reason, fix_hint = systemd_utils.describe_user_systemd_unreachable()
    assert "linger disabled" in reason
    assert "enable-linger" in fix_hint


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
