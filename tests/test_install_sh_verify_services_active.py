"""Regression tests for install.sh's ``verify_services_active`` post-install
guard.

Background: install.sh was previously silently exiting "successful" even
when its `daemon-reload` / `start` against user systemd had failed because
the calling shell was in the wrong WSL2 mount namespace. The unit files
were on disk but services were inert. ``verify_services_active`` is a
post-install check that detects this, attempts one SIGHUP + restart
recovery cycle, and otherwise prints actionable next steps.

We exercise it by sourcing the function out of install.sh into a clean
bash and putting fake ``systemctl`` / ``pgrep`` / ``kill`` wrappers on
PATH whose behavior is driven by per-test env vars.
"""

from __future__ import annotations

import os
import subprocess
import textwrap
from pathlib import Path

import pytest


REPO_ROOT = Path(__file__).resolve().parent.parent
INSTALL_SH = REPO_ROOT / "scripts" / "install.sh"


# ---------------------------------------------------------------------------
# Static guards
# ---------------------------------------------------------------------------


def test_install_sh_defines_and_invokes_verify_services_active() -> None:
    text = INSTALL_SH.read_text()
    assert "verify_services_active() {" in text, (
        "install.sh must define verify_services_active()"
    )
    assert "verify_services_active || true" in text, (
        "main() must invoke verify_services_active and tolerate non-zero "
        "(it's a diagnostic, not a hard failure)"
    )
    # Must use SIGHUP path on the user's systemd
    assert 'kill -HUP "$systemd_pid"' in text or "kill -HUP \"$systemd_pid\"" in text


def test_verify_does_not_run_on_termux() -> None:
    text = INSTALL_SH.read_text()
    # The function must short-circuit on Termux because systemctl is absent
    # and the regular path would fail noisily.
    func_start = text.index("verify_services_active() {")
    func_end = text.index("\nprint_success()", func_start)
    body = text[func_start:func_end]
    assert 'DISTRO" = "termux"' in body, (
        "verify_services_active must short-circuit on Termux"
    )


# ---------------------------------------------------------------------------
# Behavior tests — source the function, mock systemctl/pgrep/kill, observe
# ---------------------------------------------------------------------------


def _build_runner(tmp_path: Path, scenario: dict) -> tuple[Path, dict]:
    """Build a bash harness directory that:
      - has fake `systemctl`, `pgrep`, `kill` on PATH whose behavior is
        controlled by env vars
      - sources verify_services_active from install.sh into a clean shell
      - writes a state log file we can inspect after
    Returns (run_script_path, env_dict).
    """
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    state_log = tmp_path / "state.log"
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    unit_dir = fake_home / ".config" / "systemd" / "user"
    unit_dir.mkdir(parents=True)

    # Pre-populate "installed" unit files so verify sees them
    for svc in scenario.get("installed_units", []):
        (unit_dir / svc).write_text("[Unit]\n")

    # Each fake binary just logs invocation + exits per env.
    (bin_dir / "systemctl").write_text(textwrap.dedent(r"""
        #!/usr/bin/env bash
        echo "systemctl $*" >> "$STATE_LOG"
        # `list-units` is the D-Bus probe used by verify_services_active.
        if [ "$1" = "--user" ] && [ "$2" = "list-units" ]; then
            if [ "$DBUS_FAILURE" = "1" ]; then
                echo "Failed to connect to bus: No such file or directory" >&2
                exit 1
            fi
            exit 0
        fi
        # `is-active --quiet svc` — return 0 if svc in $ACTIVE_SVCS
        if [ "$1" = "--user" ] && [ "$2" = "is-active" ]; then
            svc="${@: -1}"
            case " $ACTIVE_SVCS " in
                *" $svc "*) exit 0 ;;
                *) exit 3 ;;  # systemd's "inactive" code
            esac
        fi
        # `restart svc` — mutate ACTIVE_SVCS so the second is-active sees it
        if [ "$1" = "--user" ] && [ "$2" = "restart" ]; then
            svc="${@: -1}"
            if [ "$RESTART_HEALS" = "1" ]; then
                echo "$svc" >> "$STATE_LOG.restarted"
            fi
            exit 0
        fi
        exit 0
    """).lstrip())
    (bin_dir / "systemctl").chmod(0o755)

    # `pgrep -u $USER -x systemd` returns one PID per the scenario
    (bin_dir / "pgrep").write_text(textwrap.dedent(r"""
        #!/usr/bin/env bash
        if [ -n "$FAKE_SYSTEMD_PID" ]; then
            echo "$FAKE_SYSTEMD_PID"
        fi
    """).lstrip())
    (bin_dir / "pgrep").chmod(0o755)

    # `kill -HUP PID` logs and "heals" services (mimics SIGHUP making
    # systemd pick up new unit files and restart the active ones).
    (bin_dir / "kill").write_text(textwrap.dedent(r"""
        #!/usr/bin/env bash
        echo "kill $*" >> "$STATE_LOG"
        exit 0
    """).lstrip())
    (bin_dir / "kill").chmod(0o755)

    # The harness script: source verify_services_active out of install.sh.
    # We need the function body but not the rest of install.sh, so we
    # extract it lexically.
    install_text = INSTALL_SH.read_text()
    fn_start = install_text.index("verify_services_active() {")
    fn_end = install_text.index("\nprint_success()", fn_start)
    fn_src = install_text[fn_start:fn_end]

    harness = tmp_path / "run.sh"
    harness.write_text(textwrap.dedent(f"""
        #!/usr/bin/env bash
        # `kill` is a bash builtin that shadows our fake on PATH — disable it.
        enable -n kill

        # Minimal stubs for the log_*/color helpers that verify_services_active uses
        log_info()    {{ echo "INFO: $*"; }}
        log_warn()    {{ echo "WARN: $*"; }}
        log_success() {{ echo "OK: $*"; }}

        DISTRO="ubuntu"   # not termux
        HOME="{fake_home}"

        {fn_src}

        verify_services_active
        echo "RC=$?"
    """).lstrip())
    harness.chmod(0o755)

    env = {
        **os.environ,
        "PATH": f"{bin_dir}:{os.environ.get('PATH', '')}",
        "HOME": str(fake_home),
        "STATE_LOG": str(state_log),
        "DBUS_FAILURE": "1" if scenario.get("dbus_failure") else "0",
        "ACTIVE_SVCS": " ".join(scenario.get("active_after_install", [])),
        "FAKE_SYSTEMD_PID": str(scenario.get("systemd_pid", "")),
        "RESTART_HEALS": "1" if scenario.get("restart_heals") else "0",
    }
    return harness, env


def _run(harness: Path, env: dict) -> tuple[str, int]:
    proc = subprocess.run(
        ["bash", str(harness)],
        env=env,
        capture_output=True,
        text=True,
        timeout=15,
    )
    return proc.stdout + proc.stderr, proc.returncode


def test_healthy_install_reports_success(tmp_path):
    """Both services installed AND active — happy path, no recovery."""
    harness, env = _build_runner(tmp_path, {
        "installed_units": ["songshu-dashboard.service", "songshu-gateway.service"],
        "active_after_install": ["songshu-dashboard.service", "songshu-gateway.service"],
        "dbus_failure": False,
    })
    out, _ = _run(harness, env)
    assert "OK: Services confirmed active" in out
    assert "kill -HUP" not in out  # no recovery needed


def test_dbus_unreachable_prints_namespace_hint(tmp_path):
    """WSL2 ns-mismatch case: D-Bus probe fails → friendly hint, RC=1."""
    harness, env = _build_runner(tmp_path, {
        "installed_units": ["songshu-dashboard.service", "songshu-gateway.service"],
        "dbus_failure": True,
    })
    out, _ = _run(harness, env)
    assert "RC=1" in out
    assert "mount namespace" in out or "PID 1's mount namespace" in out
    assert "nsenter" in out
    # Must not have run SIGHUP — we don't try recovery if D-Bus is dead
    # because we can't even verify the recovery worked.
    assert "kill -HUP" not in out


def test_inactive_service_triggers_sighup_and_restart(tmp_path):
    """One service installed but not active → SIGHUP + restart cycle ran."""
    harness, env = _build_runner(tmp_path, {
        "installed_units": ["songshu-dashboard.service", "songshu-gateway.service"],
        "active_after_install": ["songshu-gateway.service"],  # dashboard NOT active
        "dbus_failure": False,
        "systemd_pid": 1234,
        "restart_heals": False,  # recovery doesn't help — verify reports failure
    })
    out, rc = _run(harness, env)
    # State log captures kill -HUP 1234 and a restart call
    log = Path(env["STATE_LOG"]).read_text() if Path(env["STATE_LOG"]).exists() else ""
    assert "kill -HUP 1234" in log
    assert "systemctl --user restart" in log


def test_sighup_recovery_succeeds(tmp_path):
    """SIGHUP + restart cycle brings services back → reports success."""
    state_log_file = tmp_path / "state.log"
    # Custom systemctl: after restart is called, subsequent is-active for
    # both services returns 0. We simulate this by making is-active read
    # from a sentinel file that the restart command creates.
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    unit_dir = fake_home / ".config" / "systemd" / "user"
    unit_dir.mkdir(parents=True)
    for svc in ("songshu-dashboard.service", "songshu-gateway.service"):
        (unit_dir / svc).write_text("[Unit]\n")

    sentinel = tmp_path / "restarted"

    (bin_dir / "systemctl").write_text(textwrap.dedent(rf"""
        #!/usr/bin/env bash
        echo "systemctl $*" >> "{state_log_file}"
        if [ "$1" = "--user" ] && [ "$2" = "list-units" ]; then exit 0; fi
        if [ "$1" = "--user" ] && [ "$2" = "is-active" ]; then
            [ -f "{sentinel}" ] && exit 0 || exit 3
        fi
        if [ "$1" = "--user" ] && [ "$2" = "restart" ]; then
            touch "{sentinel}"; exit 0
        fi
        exit 0
    """).lstrip())
    (bin_dir / "systemctl").chmod(0o755)

    (bin_dir / "pgrep").write_text("#!/usr/bin/env bash\necho 9999\n")
    (bin_dir / "pgrep").chmod(0o755)
    (bin_dir / "kill").write_text(f'#!/usr/bin/env bash\necho "kill $*" >> "{state_log_file}"\n')
    (bin_dir / "kill").chmod(0o755)

    install_text = INSTALL_SH.read_text()
    fn_start = install_text.index("verify_services_active() {")
    fn_end = install_text.index("\nprint_success()", fn_start)
    fn_src = install_text[fn_start:fn_end]

    harness = tmp_path / "run.sh"
    harness.write_text(textwrap.dedent(f"""
        #!/usr/bin/env bash
        enable -n kill
        log_info()    {{ echo "INFO: $*"; }}
        log_warn()    {{ echo "WARN: $*"; }}
        log_success() {{ echo "OK: $*"; }}
        DISTRO="ubuntu"
        HOME="{fake_home}"
        {fn_src}
        verify_services_active
        echo "RC=$?"
    """).lstrip())
    harness.chmod(0o755)

    env = {**os.environ, "PATH": f"{bin_dir}:{os.environ.get('PATH', '')}", "HOME": str(fake_home)}
    proc = subprocess.run(["bash", str(harness)], env=env, capture_output=True, text=True, timeout=15)
    out = proc.stdout + proc.stderr
    assert "RC=0" in out
    assert "OK: Services recovered after SIGHUP" in out
    log = state_log_file.read_text()
    assert "kill -HUP 9999" in log
    assert "systemctl --user restart songshu-dashboard.service" in log
    assert "systemctl --user restart songshu-gateway.service" in log


def test_no_units_installed_is_noop(tmp_path):
    """If neither service unit file exists, verify is a no-op (returns 0)."""
    harness, env = _build_runner(tmp_path, {
        "installed_units": [],  # nothing installed
    })
    out, _ = _run(harness, env)
    assert "RC=0" in out
    # No systemctl / kill should have been invoked
    log_path = Path(env["STATE_LOG"])
    if log_path.exists():
        log = log_path.read_text()
        assert "kill" not in log
        # We may have done one list-units probe; that's fine. But no recovery.
        assert "restart" not in log


def test_termux_short_circuits(tmp_path):
    """On Termux, verify must return 0 immediately without touching systemctl."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    state_log = tmp_path / "state.log"
    (bin_dir / "systemctl").write_text(f'#!/usr/bin/env bash\necho "systemctl $*" >> "{state_log}"\nexit 0\n')
    (bin_dir / "systemctl").chmod(0o755)

    install_text = INSTALL_SH.read_text()
    fn_start = install_text.index("verify_services_active() {")
    fn_end = install_text.index("\nprint_success()", fn_start)
    fn_src = install_text[fn_start:fn_end]

    harness = tmp_path / "run.sh"
    harness.write_text(textwrap.dedent(f"""
        #!/usr/bin/env bash
        log_info()    {{ echo "INFO: $*"; }}
        log_warn()    {{ echo "WARN: $*"; }}
        log_success() {{ echo "OK: $*"; }}
        DISTRO="termux"
        HOME="{tmp_path}"
        {fn_src}
        verify_services_active
        echo "RC=$?"
    """).lstrip())
    harness.chmod(0o755)

    env = {**os.environ, "PATH": f"{bin_dir}:{os.environ.get('PATH', '')}"}
    proc = subprocess.run(["bash", str(harness)], env=env, capture_output=True, text=True, timeout=10)
    out = proc.stdout + proc.stderr
    assert "RC=0" in out
    assert not state_log.exists() or state_log.read_text().strip() == ""
