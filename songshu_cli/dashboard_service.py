"""systemd service management for ``songshu dashboard``."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

from songshu_cli import _systemd as systemd_utils
from songshu_cli.config import get_songshu_home

PROJECT_ROOT = Path(__file__).parent.parent.resolve()

SERVICE_NAME = "songshu-dashboard"
SERVICE_DESCRIPTION = "Songshu Dashboard - Web UI"
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 9119


_DASHBOARD_SYSTEMD_TEMPLATE = """[Unit]
Description=@DESCRIPTION@
After=network-online.target
Wants=network-online.target
StartLimitIntervalSec=0

[Service]
Type=simple
@IDENTITY_BLOCK@ExecStart=@CMD_PATH@ -m songshu_cli.main dashboard --port @PORT@ --host @HOST@ --no-open --skip-build
WorkingDirectory=@INSTALL_DIR@
@SYSTEM_ENV_BLOCK@Environment="PATH=@PATH@"
Environment="VIRTUAL_ENV=@VIRTUAL_ENV@"
Environment="SONGSHU_HOME=@SONGSHU_HOME@"
Environment="UV_NO_CONFIG=1"
Environment="SONGSHU_DASHBOARD_REQUIRE_TOKEN=1"
Restart=always
RestartSec=3
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=@WANTED_BY@
"""


UserSystemdUnavailableError = systemd_utils.UserSystemdUnavailableError
SystemScopeRequiresRootError = systemd_utils.SystemScopeRequiresRootError


def get_service_name() -> str:
    return SERVICE_NAME


def get_systemd_unit_path(system: bool = False) -> Path:
    return systemd_utils.get_systemd_unit_path(get_service_name(), system=system)


def _run_systemctl(args: list[str], *, system: bool = False, **kwargs) -> subprocess.CompletedProcess:
    return systemd_utils.run_systemctl(
        args,
        system=system,
        runner=subprocess.run,
        **kwargs,
    )


def _journalctl_cmd(system: bool = False) -> list[str]:
    return systemd_utils.journalctl_cmd(system)


def _service_scope_label(system: bool = False) -> str:
    return systemd_utils.service_scope_label(system)


def _select_systemd_scope(system: bool = False) -> bool:
    return systemd_utils.select_systemd_scope(get_service_name(), system=system)


def _require_root_for_system_service(action: str) -> None:
    systemd_utils.require_root_for_system_service("dashboard", action)


def _read_systemd_user_from_unit(unit_path: Path) -> str | None:
    return systemd_utils.read_systemd_user_from_unit(unit_path)


def _detect_venv_dir() -> Path | None:
    return systemd_utils.detect_venv_dir(PROJECT_ROOT)


def get_python_path() -> str:
    return systemd_utils.get_python_path(PROJECT_ROOT)


def _build_service_path_dirs() -> list[str]:
    return systemd_utils.build_service_path_dirs(
        project_root=PROJECT_ROOT,
        songshu_home=get_songshu_home(),
    )


def _build_user_local_paths(home: Path, path_entries: list[str]) -> list[str]:
    return systemd_utils.build_user_local_paths(home, path_entries)


def _build_wsl_interop_paths(path_entries: list[str]) -> list[str]:
    return systemd_utils.build_wsl_interop_paths(path_entries)


def _remap_path_for_user(path: str, target_home_dir: str) -> str:
    return systemd_utils.remap_path_for_user(path, target_home_dir)


def _songshu_home_for_target_user(target_home_dir: str) -> str:
    return systemd_utils.songshu_home_for_target_user(
        current_songshu_home=get_songshu_home(),
        default_home=Path.home() / ".songshu",
        target_home_dir=target_home_dir,
    )


def _system_service_identity(run_as_user: str | None = None) -> tuple[str, str, str]:
    return systemd_utils.system_service_identity("dashboard", run_as_user)


def _normalize_service_definition(text: str) -> str:
    return systemd_utils.normalize_service_definition(text)


def _render_dashboard_systemd_unit(
    *,
    python_path: str,
    working_dir: str,
    venv_dir: str,
    songshu_home: str,
    path: str,
    wanted_by: str,
    username: str | None = None,
    group_name: str | None = None,
    home_dir: str | None = None,
    host: str = DEFAULT_HOST,
    port: int = DEFAULT_PORT,
) -> str:
    identity_block = ""
    system_env_block = ""
    if username and group_name and home_dir:
        identity_block = f"User={username}\nGroup={group_name}\n"
        system_env_block = (
            f'Environment="HOME={home_dir}"\n'
            f'Environment="USER={username}"\n'
            f'Environment="LOGNAME={username}"\n'
        )

    return systemd_utils.render_unit_template(
        "songshu-dashboard.service.template",
        {
            "DESCRIPTION": SERVICE_DESCRIPTION,
            "IDENTITY_BLOCK": identity_block,
            "CMD_PATH": python_path,
            "PORT": str(port),
            "HOST": host,
            "INSTALL_DIR": working_dir,
            "SYSTEM_ENV_BLOCK": system_env_block,
            "PATH": path,
            "VIRTUAL_ENV": venv_dir,
            "SONGSHU_HOME": songshu_home,
            "WANTED_BY": wanted_by,
        },
        fallback_template=_DASHBOARD_SYSTEMD_TEMPLATE,
    )


def generate_systemd_unit(
    system: bool = False,
    run_as_user: str | None = None,
    *,
    host: str = DEFAULT_HOST,
    port: int = DEFAULT_PORT,
) -> str:
    if host not in {"127.0.0.1", "localhost", "::1"}:
        raise ValueError("Dashboard service must bind to loopback; use nginx/caddy for external access")

    python_path = get_python_path()
    working_dir = str(PROJECT_ROOT)
    detected_venv = _detect_venv_dir()
    venv_dir = str(detected_venv) if detected_venv else str(PROJECT_ROOT / "venv")

    path_entries = _build_service_path_dirs()
    resolved_node = shutil.which("node")
    if resolved_node:
        resolved_node_dir = str(Path(resolved_node).resolve().parent)
        if resolved_node_dir not in path_entries:
            path_entries.append(resolved_node_dir)

    common_bin_paths = ["/usr/local/sbin", "/usr/local/bin", "/usr/sbin", "/usr/bin", "/sbin", "/bin"]

    if system:
        username, group_name, home_dir = _system_service_identity(run_as_user)
        songshu_home = _songshu_home_for_target_user(home_dir)
        python_path = _remap_path_for_user(python_path, home_dir)
        working_dir = _remap_path_for_user(working_dir, home_dir)
        venv_dir = _remap_path_for_user(venv_dir, home_dir)
        path_entries = [_remap_path_for_user(p, home_dir) for p in path_entries]
        path_entries.extend(_build_user_local_paths(Path(home_dir), path_entries))
        path_entries.extend(_build_wsl_interop_paths(path_entries))
        path_entries.extend(common_bin_paths)
        return _render_dashboard_systemd_unit(
            python_path=python_path,
            working_dir=working_dir,
            venv_dir=venv_dir,
            songshu_home=songshu_home,
            path=":".join(path_entries),
            wanted_by="multi-user.target",
            username=username,
            group_name=group_name,
            home_dir=home_dir,
            host=host,
            port=port,
        )

    songshu_home = str(get_songshu_home().resolve())
    path_entries.extend(_build_user_local_paths(Path.home(), path_entries))
    path_entries.extend(_build_wsl_interop_paths(path_entries))
    path_entries.extend(common_bin_paths)
    return _render_dashboard_systemd_unit(
        python_path=python_path,
        working_dir=working_dir,
        venv_dir=venv_dir,
        songshu_home=songshu_home,
        path=":".join(path_entries),
        wanted_by="default.target",
        host=host,
        port=port,
    )


def systemd_unit_is_current(system: bool = False) -> bool:
    unit_path = get_systemd_unit_path(system=system)
    if not unit_path.exists():
        return False
    installed = unit_path.read_text(encoding="utf-8")
    expected_user = _read_systemd_user_from_unit(unit_path) if system else None
    expected = generate_systemd_unit(system=system, run_as_user=expected_user)
    return _normalize_service_definition(installed) == _normalize_service_definition(expected)


def refresh_systemd_unit_if_needed(system: bool = False) -> bool:
    unit_path = get_systemd_unit_path(system=system)
    if not unit_path.exists() or systemd_unit_is_current(system=system):
        return False

    expected_user = _read_systemd_user_from_unit(unit_path) if system else None
    new_unit = generate_systemd_unit(system=system, run_as_user=expected_user)
    if not system and (
        "/pytest-of-" in new_unit
        or "/hermes_test\"" in new_unit
        or "/hermes_test/" in new_unit
    ):
        return False

    unit_path.write_text(new_unit, encoding="utf-8")
    _run_systemctl(["daemon-reload"], system=system, check=True, timeout=30)
    print(f"↻ Updated dashboard {_service_scope_label(system)} service definition to match the current Songshu install")
    return True


def _ensure_web_dist_built() -> bool:
    """Make sure ``songshu_cli/web_dist/`` is populated before installing the unit.

    The generated systemd unit hardcodes ``--skip-build`` (so each restart
    doesn't redo a Vite build).  If the dist is missing when systemd first
    starts the unit, the service crashloops with ``status=1/FAILURE`` and no
    obvious cause unless the user reads journalctl.  Building once at
    ``install`` time turns that silent failure into either a working install
    or a loud error before the unit is even written.

    Lazy-imports ``_build_web_ui`` from ``main`` to avoid a circular import.
    """
    dist_index = PROJECT_ROOT / "songshu_cli" / "web_dist" / "index.html"
    if dist_index.exists():
        return True

    web_dir = PROJECT_ROOT / "web"
    if not (web_dir / "package.json").exists():
        # Packaged install with no source tree: dist should have shipped with
        # the package.  If we get here something is genuinely wrong — let
        # the caller print the error path.
        return False

    from songshu_cli.main import _build_web_ui  # noqa: PLC0415 — break cycle

    return _build_web_ui(web_dir, fatal=True)


def systemd_install(force: bool = False, system: bool = False, run_as_user: str | None = None) -> None:
    if system:
        _require_root_for_system_service("install")

    unit_path = get_systemd_unit_path(system=system)
    scope_flag = " --system" if system else ""

    if unit_path.exists() and not force:
        if not systemd_unit_is_current(system=system):
            if not system:
                systemd_utils.preflight_user_systemd(
                    service_name=get_service_name(),
                    service_command="songshu dashboard --port 9119 --host 127.0.0.1",
                )
            print(f"↻ Repairing outdated {_service_scope_label(system)} systemd service at: {unit_path}")
            refresh_systemd_unit_if_needed(system=system)
            _run_systemctl(["enable", get_service_name()], system=system, check=True, timeout=30)
            print(f"✓ {_service_scope_label(system).capitalize()} dashboard service definition updated")
            return
        print(f"Service already installed at: {unit_path}")
        print("Use --force to reinstall")
        return

    if not system:
        # Without this preflight, a shell that can't reach the user D-Bus
        # (common on WSL2 when the shell is in a different mount namespace
        # than `systemd --user`) reaches `systemctl --user enable` and dies
        # with a raw CalledProcessError traceback. The preflight raises
        # UserSystemdUnavailableError instead, which the command dispatcher
        # turns into the same actionable WSL2 guidance that `start` prints.
        systemd_utils.preflight_user_systemd(
            service_name=get_service_name(),
            service_command="songshu dashboard --port 9119 --host 127.0.0.1",
        )

    # The unit we are about to write uses --skip-build for fast restarts; that
    # only works if the dist already exists.  Build it now so the user sees a
    # build error here instead of an infinite restart loop later.
    if not _ensure_web_dist_built():
        web_dir = PROJECT_ROOT / "web"
        dist_dir = PROJECT_ROOT / "songshu_cli" / "web_dist"
        print(f"✗ Cannot install dashboard service: web UI dist missing at {dist_dir}")
        print(f"  Build it manually:  cd {web_dir} && npm install && npm run build")
        sys.exit(1)

    unit_path.parent.mkdir(parents=True, exist_ok=True)
    print(f"Installing {_service_scope_label(system)} systemd service to: {unit_path}")
    unit_path.write_text(
        generate_systemd_unit(system=system, run_as_user=run_as_user),
        encoding="utf-8",
    )

    _run_systemctl(["daemon-reload"], system=system, check=True, timeout=30)
    _run_systemctl(["enable", get_service_name()], system=system, check=True, timeout=30)

    print()
    print(f"✓ {_service_scope_label(system).capitalize()} dashboard service installed and enabled!")
    print()
    print("Next steps:")
    print(f"  {'sudo ' if system else ''}songshu dashboard start{scope_flag}              # Start the dashboard")
    print(f"  {'sudo ' if system else ''}songshu dashboard status{scope_flag}             # Check status")
    print(f"  {'journalctl' if system else 'journalctl --user'} -u {get_service_name()} -f  # View logs")
    print()

    if system:
        configured_user = _read_systemd_user_from_unit(unit_path)
        if configured_user:
            print(f"Configured to run as: {configured_user}")
    else:
        systemd_utils.ensure_linger_enabled("dashboard service")


def systemd_uninstall(system: bool = False) -> None:
    system = _select_systemd_scope(system)
    if system:
        _require_root_for_system_service("uninstall")
    else:
        systemd_utils.preflight_user_systemd(
            service_name=get_service_name(),
            service_command="songshu dashboard --port 9119 --host 127.0.0.1",
        )

    _run_systemctl(["stop", get_service_name()], system=system, check=False, timeout=30)
    _run_systemctl(["disable", get_service_name()], system=system, check=False, timeout=30)

    unit_path = get_systemd_unit_path(system=system)
    if unit_path.exists():
        unit_path.unlink()
        print(f"✓ Removed {unit_path}")

    _run_systemctl(["daemon-reload"], system=system, check=True, timeout=30)
    print(f"✓ {_service_scope_label(system).capitalize()} dashboard service uninstalled")


def _require_service_installed(action: str, system: bool = False) -> None:
    unit_path = get_systemd_unit_path(system=system)
    if not unit_path.exists():
        scope_flag = " --system" if system else ""
        print("✗ Dashboard service is not installed")
        print(f"  Run: {'sudo ' if system else ''}songshu dashboard install{scope_flag}")
        sys.exit(1)


def systemd_start(system: bool = False) -> None:
    system = _select_systemd_scope(system)
    if system:
        _require_root_for_system_service("start")
    else:
        systemd_utils.preflight_user_systemd(
            service_name=get_service_name(),
            service_command="songshu dashboard --port 9119 --host 127.0.0.1",
        )
    _require_service_installed("start", system=system)
    refresh_systemd_unit_if_needed(system=system)
    _run_systemctl(["start", get_service_name()], system=system, check=True, timeout=30)
    print(f"✓ {_service_scope_label(system).capitalize()} dashboard service started")


def systemd_stop(system: bool = False) -> None:
    system = _select_systemd_scope(system)
    if system:
        _require_root_for_system_service("stop")
    else:
        systemd_utils.preflight_user_systemd(
            service_name=get_service_name(),
            service_command="songshu dashboard --port 9119 --host 127.0.0.1",
        )
    _require_service_installed("stop", system=system)
    _run_systemctl(["stop", get_service_name()], system=system, check=True, timeout=30)
    print(f"✓ {_service_scope_label(system).capitalize()} dashboard service stopped")


def systemd_restart(system: bool = False) -> None:
    system = _select_systemd_scope(system)
    if system:
        _require_root_for_system_service("restart")
    else:
        systemd_utils.preflight_user_systemd(
            service_name=get_service_name(),
            service_command="songshu dashboard --port 9119 --host 127.0.0.1",
        )
    _require_service_installed("restart", system=system)
    refresh_systemd_unit_if_needed(system=system)
    _run_systemctl(["restart", get_service_name()], system=system, check=True, timeout=30)
    print(f"✓ {_service_scope_label(system).capitalize()} dashboard service restarted")


def _scan_dashboard_pids_via_proc() -> list[int]:
    """Return PIDs of running dashboard processes by scanning ``/proc``.

    Used by the degraded user-D-Bus status path. Reading ``/proc/PID/cmdline``
    directly avoids the fork-race in ``_find_stale_dashboard_pids`` (where
    ``ps`` can capture a forked-but-not-yet-exec'd child of the status command
    itself and report it as a "stale dashboard"). ``/proc`` is always coherent:
    once the child exec's into ``ps``, its cmdline no longer matches.
    """
    self_pid = os.getpid()
    parent_pid = os.getppid()
    patterns = (
        b"songshu_cli.main\x00dashboard",
        b"songshu_cli/main.py\x00dashboard",
        b"songshu\x00dashboard",
    )
    found: list[int] = []
    try:
        entries = list(os.scandir("/proc"))
    except OSError:
        return []

    for entry in entries:
        if not entry.name.isdigit():
            continue
        pid = int(entry.name)
        if pid in (self_pid, parent_pid):
            continue
        try:
            with open(f"/proc/{pid}/cmdline", "rb") as f:
                cmdline = f.read()
        except OSError:
            continue
        if any(pat in cmdline for pat in patterns):
            found.append(pid)
    return found


def _print_degraded_user_dashboard_status(
    unit_path: Path,
    unreachable: tuple[str, str],
    scope_flag: str,
    *,
    deep: bool,
) -> None:
    """Print user-scope dashboard status without contacting the user D-Bus session.

    Mirror of the gateway degraded path: ``songshu dashboard status`` is a
    diagnostic command and must not raise just because the calling shell sits
    in a foreign mount namespace from ``systemd --user`` (WSL2). Fall back to
    a process-table scan, which doesn't need D-Bus.
    """
    reason, fix_hint = unreachable

    print(f"⚠ {reason}")
    print("  Showing degraded status — start/stop/restart will not work")
    print("  from this shell until the user D-Bus session is reachable.")
    print()
    print("  To restore full control:")
    print(fix_hint)
    print()
    print(f"Service unit: {unit_path}")

    pids = _scan_dashboard_pids_via_proc()
    if pids:
        joined = ", ".join(str(p) for p in pids)
        print(f"✓ Dashboard process(es) detected via /proc scan: {joined}")
    else:
        print("✗ No running dashboard process detected")
        print(f"  After fixing the shell, run: songshu dashboard start{scope_flag}")

    print()
    linger_enabled, _ = systemd_utils.get_systemd_linger_status()
    if linger_enabled is True:
        print("✓ Systemd linger is enabled (service survives logout)")
    elif linger_enabled is False:
        print("⚠ Systemd linger is disabled (dashboard may stop when you log out)")
        print("  Run: sudo loginctl enable-linger $USER")

    if deep:
        print()
        print("Recent logs (read-only, may be empty if journal is user-scoped):")
        log_cmd = _journalctl_cmd(False) + ["-u", get_service_name(), "-n", "20", "--no-pager"]
        try:
            subprocess.run(log_cmd, timeout=10, check=False)
        except (subprocess.TimeoutExpired, OSError):
            pass


def systemd_status(deep: bool = False, system: bool = False, full: bool = False) -> None:
    system = _select_systemd_scope(system)
    unit_path = get_systemd_unit_path(system=system)
    scope_flag = " --system" if system else ""

    if not unit_path.exists():
        print("✗ Dashboard service is not installed")
        print(f"  Run: {'sudo ' if system else ''}songshu dashboard install{scope_flag}")
        return

    if not system:
        # status is read-only — never raise here. If user D-Bus is unreachable
        # (common on WSL2 shells in a foreign mount namespace), degrade to an
        # on-disk + /proc-based status instead of aborting.
        unreachable = systemd_utils.describe_user_systemd_unreachable()
        if unreachable is not None:
            _print_degraded_user_dashboard_status(
                unit_path, unreachable, scope_flag, deep=deep,
            )
            return

    if not systemd_unit_is_current(system=system):
        print("⚠ Installed dashboard service definition is outdated")
        print(f"  Run: {'sudo ' if system else ''}songshu dashboard restart{scope_flag}  # auto-refreshes the unit")
        print()

    status_cmd = ["status", get_service_name(), "--no-pager"]
    if full:
        status_cmd.append("-l")
    _run_systemctl(status_cmd, system=system, capture_output=False, timeout=10)

    result = _run_systemctl(
        ["is-active", get_service_name()],
        system=system,
        capture_output=True,
        text=True,
        timeout=10,
    )
    status = result.stdout.strip()
    if status == "active":
        print(f"✓ {_service_scope_label(system).capitalize()} dashboard service is running")
    else:
        print(f"✗ {_service_scope_label(system).capitalize()} dashboard service is stopped")
        print(f"  Run: {'sudo ' if system else ''}songshu dashboard start{scope_flag}")

    configured_user = _read_systemd_user_from_unit(unit_path) if system else None
    if configured_user:
        print(f"Configured to run as: {configured_user}")

    if system:
        print("✓ System service starts at boot without requiring systemd linger")
    elif deep:
        systemd_utils.print_systemd_linger_guidance()

    if deep:
        print()
        print("Recent logs:")
        log_cmd = _journalctl_cmd(system) + ["-u", get_service_name(), "-n", "20", "--no-pager"]
        if full:
            log_cmd.append("-l")
        subprocess.run(log_cmd, timeout=10)


def dashboard_service_command(args) -> None:
    if not systemd_utils.supports_systemd_services():
        print("Dashboard service management is only supported on Linux systems with systemd.")
        print("Run manually instead: songshu dashboard --port 9119 --host 127.0.0.1")
        sys.exit(1)

    command = getattr(args, "dashboard_command", None)
    system = getattr(args, "system", False)

    try:
        if command == "install":
            systemd_install(
                force=getattr(args, "force", False),
                system=system,
                run_as_user=getattr(args, "run_as_user", None),
            )
        elif command == "uninstall":
            systemd_uninstall(system=system)
        elif command == "start":
            systemd_start(system=system)
        elif command == "stop":
            systemd_stop(system=system)
        elif command == "restart":
            systemd_restart(system=system)
        elif command == "status":
            systemd_status(
                deep=getattr(args, "deep", False),
                system=system,
                full=getattr(args, "full", False),
            )
        else:
            print("Unknown dashboard service command")
            sys.exit(1)
    except UserSystemdUnavailableError as e:
        print("Dashboard user service is not reachable:")
        print(str(e))
        sys.exit(1)
    except SystemScopeRequiresRootError as e:
        print(str(e))
        sys.exit(1)
