"""Tests for the SIGHUP fallback used when `systemctl --user daemon-reload`
fails to reach the user D-Bus (the WSL2 mount-namespace failure mode).
"""

from __future__ import annotations

import os
import signal
import subprocess

import pytest

import songshu_cli._systemd as systemd_utils


def _dbus_failure(cmd):
    """Build a CalledProcessError that mimics the WSL2 D-Bus failure."""
    return subprocess.CalledProcessError(
        returncode=1,
        cmd=cmd,
        output=b"",
        stderr=b"Failed to connect to bus: No such file or directory\n",
    )


def _failing_runner(expected_failure_cmd):
    """Return a fake subprocess.run that raises only on the matching cmd."""

    def fake(cmd, **kwargs):
        if cmd == expected_failure_cmd:
            raise _dbus_failure(cmd)
        return subprocess.CompletedProcess(args=cmd, returncode=0, stdout=b"", stderr=b"")

    return fake


@pytest.fixture
def kill_recorder(monkeypatch):
    """Capture all os.kill calls and prevent them from actually firing."""
    sent: list[tuple[int, int]] = []

    def fake_kill(pid, sig):
        sent.append((pid, sig))

    monkeypatch.setattr(os, "kill", fake_kill)
    return sent


def test_user_daemon_reload_falls_back_to_sighup(monkeypatch, kill_recorder):
    """When user daemon-reload fails with D-Bus error, SIGHUP is sent and
    the caller receives a synthesized success result."""
    monkeypatch.setattr(systemd_utils, "_find_user_systemd_pid", lambda: 4242)

    result = systemd_utils.run_systemctl(
        ["daemon-reload"],
        system=False,
        runner=_failing_runner(["systemctl", "--user", "daemon-reload"]),
        check=True,
    )

    assert result.returncode == 0
    assert kill_recorder == [(4242, signal.SIGHUP)]


def test_user_daemon_reload_succeeds_without_fallback(monkeypatch, kill_recorder):
    """Happy path: daemon-reload succeeds, no fallback used, no SIGHUP sent."""
    monkeypatch.setattr(systemd_utils, "_find_user_systemd_pid", lambda: 4242)

    def healthy_runner(cmd, **kwargs):
        return subprocess.CompletedProcess(args=cmd, returncode=0, stdout=b"", stderr=b"")

    result = systemd_utils.run_systemctl(
        ["daemon-reload"], system=False, runner=healthy_runner, check=True
    )

    assert result.returncode == 0
    assert kill_recorder == []


def test_fallback_only_triggers_for_daemon_reload(monkeypatch, kill_recorder):
    """`start`/`stop`/`enable` genuinely need D-Bus — they must NOT be silently
    masked by a SIGHUP fallback."""
    monkeypatch.setattr(systemd_utils, "_find_user_systemd_pid", lambda: 4242)

    for verb_args in (
        ["start", "songshu-gateway.service"],
        ["stop", "songshu-dashboard.service"],
        ["enable", "songshu-gateway.service"],
        ["restart", "songshu-gateway.service"],
        ["disable", "songshu-gateway.service"],
    ):
        runner = _failing_runner(["systemctl", "--user"] + verb_args)
        with pytest.raises(subprocess.CalledProcessError):
            systemd_utils.run_systemctl(verb_args, system=False, runner=runner, check=True)

    assert kill_recorder == [], "no SIGHUP should be sent for non-reload verbs"


def test_fallback_does_not_apply_to_system_scope(monkeypatch, kill_recorder):
    """system-scope systemctl talks to PID 1's systemd over a different bus
    path; SIGHUP-ing the user systemd would be wrong there."""
    monkeypatch.setattr(systemd_utils, "_find_user_systemd_pid", lambda: 4242)

    runner = _failing_runner(["systemctl", "daemon-reload"])
    with pytest.raises(subprocess.CalledProcessError):
        systemd_utils.run_systemctl(
            ["daemon-reload"], system=True, runner=runner, check=True
        )

    assert kill_recorder == []


def test_fallback_re_raises_when_user_systemd_pid_not_found(monkeypatch, kill_recorder):
    """If we can't locate `systemd --user`, propagate the original error so
    the caller knows to surface a real diagnostic."""
    monkeypatch.setattr(systemd_utils, "_find_user_systemd_pid", lambda: None)

    runner = _failing_runner(["systemctl", "--user", "daemon-reload"])
    with pytest.raises(subprocess.CalledProcessError):
        systemd_utils.run_systemctl(
            ["daemon-reload"], system=False, runner=runner, check=True
        )

    assert kill_recorder == []


def test_fallback_re_raises_when_kill_fails(monkeypatch):
    """If SIGHUP delivery itself errors (e.g. ESRCH after the systemd PID
    raced and exited), re-raise the original CalledProcessError so the
    caller doesn't get a false success."""
    monkeypatch.setattr(systemd_utils, "_find_user_systemd_pid", lambda: 4242)

    def kill_raises(pid, sig):
        raise OSError("ESRCH: No such process")

    monkeypatch.setattr(os, "kill", kill_raises)

    runner = _failing_runner(["systemctl", "--user", "daemon-reload"])
    with pytest.raises(subprocess.CalledProcessError):
        systemd_utils.run_systemctl(
            ["daemon-reload"], system=False, runner=runner, check=True
        )


def test_find_user_systemd_pid_handles_missing_proc(monkeypatch):
    """If /proc is unreadable (containers, weird mounts), return None
    cleanly instead of crashing."""
    def scandir_raises(path):
        raise OSError("permission denied")

    monkeypatch.setattr(os, "scandir", scandir_raises)
    assert systemd_utils._find_user_systemd_pid() is None


def test_find_user_systemd_pid_locates_real_process():
    """Integration smoke test: on a host with `systemd --user` running for
    the current user, locate it. Skipped if not in such an env (e.g. CI
    without systemd, or macOS)."""
    # Quick check that systemd --user is plausibly running
    if not os.path.exists(f"/run/user/{os.getuid()}"):
        pytest.skip("no /run/user/$UID — systemd --user not active in this env")

    pid = systemd_utils._find_user_systemd_pid()
    if pid is None:
        pytest.skip("no systemd --user process for current uid")

    # Verify it really is what we think it is
    assert os.path.exists(f"/proc/{pid}/comm")
    with open(f"/proc/{pid}/comm") as f:
        assert f.read().strip() == "systemd"
    with open(f"/proc/{pid}/cmdline", "rb") as f:
        assert b"--user" in f.read().split(b"\x00")
