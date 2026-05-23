"""Shared systemd helpers for Songshu CLI services."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Callable

PROJECT_ROOT = Path(__file__).parent.parent.resolve()


class UserSystemdUnavailableError(RuntimeError):
    """Raised when ``systemctl --user`` cannot reach the user session."""


class SystemScopeRequiresRootError(RuntimeError):
    """Raised when a system-scope service operation needs root."""

    def __str__(self) -> str:
        return self.args[0] if self.args else ""


def is_linux() -> bool:
    return sys.platform.startswith("linux")


def is_macos() -> bool:
    return sys.platform == "darwin"


def is_windows() -> bool:
    return sys.platform == "win32"


def service_scope_label(system: bool = False) -> str:
    return "system" if system else "user"


def get_systemd_unit_path(service_name: str, system: bool = False) -> Path:
    if system:
        return Path("/etc/systemd/system") / f"{service_name}.service"
    return Path.home() / ".config" / "systemd" / "user" / f"{service_name}.service"


def normalize_service_definition(text: str) -> str:
    normalized: list[str] = []
    for line in text.strip().splitlines():
        stripped = line.rstrip()
        # The generated service PATH intentionally includes user-local bins and,
        # on WSL, Windows interop paths. Those entries can vary across shells
        # without changing the service's executable, working directory, venv, or
        # SONGSHU_HOME. Treat PATH as volatile for staleness checks so
        # `songshu gateway install` does not try to repair an otherwise current
        # unit just because the caller opened a different terminal.
        if stripped.startswith('Environment="PATH='):
            normalized.append('Environment="PATH=__SONGSHU_SERVICE_PATH__"')
        else:
            normalized.append(stripped)
    return "\n".join(normalized)


def read_systemd_user_from_unit(unit_path: Path) -> str | None:
    if not unit_path.exists():
        return None

    for line in unit_path.read_text(encoding="utf-8").splitlines():
        if line.startswith("User="):
            value = line.split("=", 1)[1].strip()
            return value or None
    return None


def _user_dbus_socket_path() -> Path:
    xdg = os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}"
    return Path(xdg) / "bus"


def _user_systemd_private_socket_path() -> Path:
    xdg = os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}"
    return Path(xdg) / "systemd" / "private"


def _probe_user_systemd_socket(timeout: float = 0.2) -> tuple[bool, str]:
    """Probe the user D-Bus / systemd-private sockets.

    Returns ``(ready, reason)`` where reason is one of:
      - ``"ok"``: connect succeeded
      - ``"no-socket"``: neither socket file exists (most common when
        the user shell is in a different mount namespace than
        ``systemd --user``, e.g. WSL2 shells that don't enter PID 1's ns)
      - ``"connect-failed"``: socket file exists but ``connect()`` failed
        (stale socket / systemd --user hung)
    """
    import socket

    candidates = [
        path for path in (_user_dbus_socket_path(), _user_systemd_private_socket_path()) if path.exists()
    ]
    if not candidates:
        return False, "no-socket"

    for path in candidates:
        sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        try:
            sock.settimeout(timeout)
            sock.connect(str(path))
            return True, "ok"
        except OSError:
            continue
        finally:
            sock.close()

    return False, "connect-failed"


def _user_systemd_socket_ready() -> bool:
    return _probe_user_systemd_socket()[0]


def user_systemd_socket_reachable() -> bool:
    """Read-only probe of the user D-Bus / systemd-private socket.

    Suitable for ``*-status`` commands that must never abort just because
    the calling shell can't reach the user manager (e.g. WSL2 shells in a
    different mount namespace than ``systemd --user``).
    """
    ensure_user_systemd_env()
    return _user_systemd_socket_ready()


def describe_user_systemd_unreachable() -> tuple[str, str] | None:
    """Return ``(reason, fix_hint)`` if user D-Bus is not reachable, else ``None``.

    Both strings are pre-formatted (possibly multi-line) text. Callers should
    print them and continue with a degraded code path — this helper itself
    never raises and never invokes ``systemctl``.
    """
    if user_systemd_socket_reachable():
        return None

    linger_enabled, linger_detail = get_systemd_linger_status()
    if linger_enabled is True:
        _, probe_reason = _probe_user_systemd_socket()
        return _format_linger_enabled_failure(probe_reason)

    return (
        f"User D-Bus session is not available ({linger_detail or 'linger disabled'}).",
        "  sudo loginctl enable-linger $USER",
    )


def ensure_user_systemd_env() -> None:
    uid = os.getuid()
    if "XDG_RUNTIME_DIR" not in os.environ:
        runtime_dir = f"/run/user/{uid}"
        if Path(runtime_dir).exists():
            os.environ["XDG_RUNTIME_DIR"] = runtime_dir

    if "DBUS_SESSION_BUS_ADDRESS" not in os.environ:
        xdg_runtime = os.environ.get("XDG_RUNTIME_DIR", f"/run/user/{uid}")
        bus_path = Path(xdg_runtime) / "bus"
        if bus_path.exists():
            os.environ["DBUS_SESSION_BUS_ADDRESS"] = f"unix:path={bus_path}"


def systemctl_cmd(system: bool = False) -> list[str]:
    if not system:
        ensure_user_systemd_env()
    return ["systemctl"] if system else ["systemctl", "--user"]


def journalctl_cmd(system: bool = False) -> list[str]:
    return ["journalctl"] if system else ["journalctl", "--user"]


def _find_user_systemd_pid() -> int | None:
    """Return the PID of this user's ``systemd --user`` if running, else None.

    Scans ``/proc`` for a ``systemd`` process owned by the current UID that
    was invoked with the ``--user`` flag. ``/proc`` is visible across mount
    namespaces, so this works even when the calling shell can't reach the
    user D-Bus socket (the original symptom we're recovering from).
    """
    import signal  # noqa: F401  # imported to surface ImportError early in tests

    uid = os.getuid()
    try:
        entries = list(os.scandir("/proc"))
    except OSError:
        return None

    for entry in entries:
        if not entry.name.isdigit():
            continue
        try:
            if entry.stat().st_uid != uid:
                continue
            with open(f"/proc/{entry.name}/comm", "r", encoding="utf-8") as f:
                if f.read().strip() != "systemd":
                    continue
            with open(f"/proc/{entry.name}/cmdline", "rb") as f:
                cmdline = f.read().split(b"\x00")
            if b"--user" not in cmdline:
                continue
        except OSError:
            continue
        return int(entry.name)
    return None


def _sighup_user_systemd() -> bool:
    """Send SIGHUP to the user's ``systemd --user`` process.

    Per ``systemd(1)``, SIGHUP causes systemd to reload its configuration —
    equivalent to ``systemctl daemon-reload``. This works without D-Bus, so
    it recovers the case where the calling shell is in the wrong mount
    namespace (common on WSL2) and ``systemctl --user daemon-reload`` fails
    with "Failed to connect to bus".

    Returns True if the signal was delivered, False otherwise.
    """
    import signal

    pid = _find_user_systemd_pid()
    if pid is None:
        return False
    try:
        os.kill(pid, signal.SIGHUP)
        return True
    except OSError:
        return False


def run_systemctl(
    args: list[str],
    *,
    system: bool = False,
    runner: Callable[..., subprocess.CompletedProcess] = subprocess.run,
    **kwargs,
) -> subprocess.CompletedProcess:
    cmd = systemctl_cmd(system) + args
    try:
        return runner(cmd, **kwargs)
    except FileNotFoundError:
        raise RuntimeError("systemctl is not available on this system") from None
    except subprocess.CalledProcessError as exc:
        # WSL2 + systemd recovery: `daemon-reload` against user systemd can
        # fail when this shell is in a different mount namespace than
        # `systemd --user`, because /run/user/$UID/bus isn't visible. The
        # rest of the install would then leave fresh unit files on disk
        # that systemd never re-reads. Substitute SIGHUP, which is the
        # documented D-Bus-free equivalent of daemon-reload, but ONLY for
        # this one specific command + user scope — every other systemctl
        # verb (start/stop/enable/disable/restart/...) genuinely needs
        # D-Bus and can't be faked.
        if not system and args == ["daemon-reload"] and _sighup_user_systemd():
            return subprocess.CompletedProcess(
                args=cmd,
                returncode=0,
                stdout=b"" if isinstance(exc.stdout, (bytes, bytearray)) else "",
                stderr=b"" if isinstance(exc.stderr, (bytes, bytearray)) else "",
            )
        raise


def systemd_operational(system: bool = False) -> bool:
    try:
        result = run_systemctl(
            ["is-system-running"],
            system=system,
            capture_output=True,
            text=True,
            timeout=5,
        )
        status = result.stdout.strip().lower()
        return status in {"running", "degraded", "starting", "initializing"}
    except (RuntimeError, subprocess.TimeoutExpired, OSError):
        return False


def supports_systemd_services() -> bool:
    if not is_linux():
        return False
    from songshu_constants import is_termux, is_wsl

    if is_termux():
        return False
    if shutil.which("systemctl") is None:
        return False
    if is_wsl():
        return systemd_operational(system=True)
    return True


def get_systemd_linger_status() -> tuple[bool | None, str]:
    from songshu_constants import is_termux

    if is_termux():
        return None, "not supported in Termux"
    if not is_linux():
        return None, "not supported on this platform"

    if not shutil.which("loginctl"):
        return None, "loginctl not found"

    username = os.getenv("USER") or os.getenv("LOGNAME")
    if not username:
        try:
            import pwd

            username = pwd.getpwuid(os.getuid()).pw_name
        except Exception:
            return None, "could not determine current user"

    try:
        result = subprocess.run(
            ["loginctl", "show-user", username, "--property=Linger", "--value"],
            capture_output=True,
            text=True,
            check=False,
            timeout=10,
        )
    except Exception as e:
        return None, str(e)

    if result.returncode != 0:
        detail = (result.stderr or result.stdout or f"exit {result.returncode}").strip()
        return None, detail or "loginctl query failed"

    value = (result.stdout or "").strip().lower()
    if value in {"yes", "true", "1"}:
        return True, ""
    if value in {"no", "false", "0"}:
        return False, ""

    rendered = value or "<empty>"
    return None, f"unexpected loginctl output: {rendered}"


def _wait_for_user_dbus_socket(timeout: float = 3.0) -> bool:
    import time

    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if _user_systemd_socket_ready():
            ensure_user_systemd_env()
            return True
        time.sleep(0.2)
    return _user_systemd_socket_ready()


def _read_mountinfo() -> str:
    """Return ``/proc/self/mountinfo`` content, or ``""`` if unreadable.

    Extracted so tests can substitute a fixture without monkeypatching
    ``Path.read_text`` globally.
    """
    try:
        return Path("/proc/self/mountinfo").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def detect_user_runtime_stacked_overlay(uid: int | None = None) -> dict | None:
    """Detect a tmpfs stacked on top of ``/run/user/$UID``.

    On WSL2 with WSLg enabled, the WSL init scripts mount a separate tmpfs at
    ``/run/user/$UID`` on top of the one ``systemd-logind`` already created
    for the user session. The WSLg tmpfs holds wayland-0 / vscode-ipc sockets
    but is empty of the systemd D-Bus socket. The underlying systemd tmpfs
    (with ``bus`` and ``systemd/private``) becomes inaccessible by path, so
    every ``systemctl --user`` from a normal shell fails — even though
    ``ss -lx`` still shows the sockets as LISTEN.

    Returns a dict with keys ``top_mount_id``, ``bottom_mount_id``,
    ``top_devminor``, ``bottom_devminor`` when a stack is detected. Returns
    ``None`` otherwise.

    The detector reads ``/proc/self/mountinfo`` directly (no subprocess), so
    it's cheap enough to call from preflight / status without measurable cost.
    """
    if uid is None:
        uid = os.getuid()
    target = f"/run/user/{uid}"
    raw = _read_mountinfo()
    if not raw:
        return None

    matches: list[tuple[int, int, str]] = []
    for line in raw.splitlines():
        fields = line.split()
        if len(fields) < 5:
            continue
        try:
            mount_id = int(fields[0])
            parent_id = int(fields[1])
            dev = fields[2]
        except ValueError:
            continue
        mountpoint = fields[4]
        if mountpoint != target:
            continue
        matches.append((mount_id, parent_id, dev))

    if len(matches) < 2:
        return None

    # Find a pair where one mount sits on top of another at the same path.
    # mountinfo lists parent_id of the stacked mount as the previous mount on
    # the same point — that's the signature.
    by_id = {m[0]: m for m in matches}
    for mid, pid, dev in matches:
        if pid in by_id:
            bottom = by_id[pid]
            return {
                "top_mount_id": mid,
                "bottom_mount_id": bottom[0],
                "top_devminor": dev,
                "bottom_devminor": bottom[2],
            }

    # Fallback: just report the highest-id mount as the top (best effort).
    matches.sort(key=lambda m: m[0])
    top = matches[-1]
    bottom = matches[0]
    return {
        "top_mount_id": top[0],
        "bottom_mount_id": bottom[0],
        "top_devminor": top[2],
        "bottom_devminor": bottom[2],
    }


def _format_linger_enabled_failure(probe_reason: str) -> tuple[str, str]:
    """Build (reason, fix_hint) for the linger-enabled-but-not-ready branch.

    The dominant WSL2 cause is WSLg stacking its own tmpfs on top of
    ``/run/user/$UID``, hiding the systemd D-Bus / private sockets. Detect
    that specific situation and recommend a lazy umount — the real fix.

    The "different mount namespace" hint we used to print is wrong for this
    case: WSL2 shells share the systemd-user mount namespace, they just
    can't see through the stacked overlay. Falling back to ``nsenter`` did
    nothing for the user, so the old hint is gone.
    """
    from songshu_constants import is_wsl

    uid = os.getuid()
    on_wsl = is_wsl()

    if probe_reason == "connect-failed":
        reason = (
            "User systemd socket exists but is not accepting connections "
            "(systemd --user may be hung or stale)."
        )
        fix_hint = (
            f"  systemctl --user daemon-reexec\n"
            f"  systemctl restart user@{uid}.service   # may require sudo"
        )
        return reason, fix_hint

    # probe_reason == "no-socket" (or unknown)
    overlay = detect_user_runtime_stacked_overlay(uid)

    if overlay is not None:
        reason = (
            f"A second tmpfs is stacked on top of /run/user/{uid}, "
            "hiding systemd's D-Bus socket from this shell."
        )
        wslg_note = (
            "  This is the WSLg X11/Wayland runtime dir overlaying systemd's\n"
            "  user runtime dir — a known WSL2 issue.\n"
            if on_wsl
            else "  (Two mounts are stacked at this mountpoint.)\n"
        )
        fix_hint = (
            f"{wslg_note}"
            "\n"
            "  Detach the overlay (lazy umount keeps existing WSLg / vscode\n"
            "  socket handles alive — your editor stays connected):\n"
            f"    sudo umount -l /run/user/{uid}\n"
            "\n"
            "  Verify the bus is now visible:\n"
            f"    ls /run/user/{uid}/bus /run/user/{uid}/systemd/private\n"
            "    systemctl --user is-system-running\n"
            "\n"
            "  If you want the WSLg overlay back later, restart WSL from\n"
            "  PowerShell:  wsl --shutdown"
        )
        return reason, fix_hint

    if on_wsl:
        # Linger is on, no overlay, still no socket — rare. Likely user@.service
        # hasn't completed startup yet, or systemd-logind hasn't created the
        # runtime dir for this session.
        reason = (
            "User systemd control sockets are not visible to this shell "
            "(linger is enabled, so the service should be running)."
        )
        fix_hint = (
            "  Try the following, in order:\n"
            "    systemctl --user daemon-reexec\n"
            f"    sudo systemctl restart user@{uid}.service\n"
            "\n"
            "  If the problem persists, open a fresh Windows Terminal tab\n"
            "  (plain `wsl`, no flags) and retry."
        )
        return reason, fix_hint

    reason = "User systemd control sockets are missing even though linger is enabled."
    fix_hint = (
        f"  systemctl start user@{uid}.service\n"
        "  (may require sudo; try again after the command succeeds)"
    )
    return reason, fix_hint


def _raise_user_systemd_unavailable(
    username: str,
    *,
    service_command: str,
    reason: str,
    fix_hint: str,
) -> None:
    msg = (
        f"{reason}\n"
        "  systemctl --user cannot reach the user D-Bus session in this shell.\n"
        "\n"
        "  To fix:\n"
        f"{fix_hint}\n"
        "\n"
        "  Alternative: run the service in the foreground:\n"
        f"    {service_command}"
    )
    raise UserSystemdUnavailableError(msg)


def preflight_user_systemd(
    *,
    service_name: str,
    service_command: str,
    auto_enable_linger: bool = True,
) -> None:
    ensure_user_systemd_env()
    if _user_systemd_socket_ready():
        return

    import getpass

    username = getpass.getuser()
    linger_enabled, linger_detail = get_systemd_linger_status()

    if linger_enabled is True:
        if _wait_for_user_dbus_socket(timeout=3.0):
            return
        ready, probe_reason = _probe_user_systemd_socket()
        reason, fix_hint = _format_linger_enabled_failure(probe_reason)
        _raise_user_systemd_unavailable(
            username,
            service_command=service_command,
            reason=reason,
            fix_hint=fix_hint,
        )

    if auto_enable_linger and shutil.which("loginctl"):
        try:
            result = subprocess.run(
                ["loginctl", "enable-linger", username],
                capture_output=True,
                text=True,
                check=False,
                timeout=30,
            )
        except Exception as exc:
            _raise_user_systemd_unavailable(
                username,
                service_command=service_command,
                reason=f"loginctl enable-linger failed ({exc}).",
                fix_hint=f"  sudo loginctl enable-linger {username}",
            )
        else:
            if result.returncode == 0:
                if _wait_for_user_dbus_socket(timeout=5.0):
                    print(f"✓ Enabled linger for {username} — user D-Bus now available")
                    return
                _raise_user_systemd_unavailable(
                    username,
                    service_command=service_command,
                    reason="Linger was enabled, but the user D-Bus socket did not appear.",
                    fix_hint=(
                        "  Log out and log back in, then re-run the command.\n"
                        f"  Or reboot and run: systemctl --user start {service_name}"
                    ),
                )
            detail = (result.stderr or result.stdout or f"exit {result.returncode}").strip()
            _raise_user_systemd_unavailable(
                username,
                service_command=service_command,
                reason=f"loginctl enable-linger was denied: {detail}",
                fix_hint=f"  sudo loginctl enable-linger {username}",
            )

    _raise_user_systemd_unavailable(
        username,
        service_command=service_command,
        reason=f"User D-Bus session is not available ({linger_detail or 'linger disabled'}).",
        fix_hint=f"  sudo loginctl enable-linger {username}",
    )


def print_systemd_linger_guidance() -> None:
    linger_enabled, linger_detail = get_systemd_linger_status()
    if linger_enabled is True:
        print("✓ Systemd linger is enabled (service survives logout)")
    elif linger_enabled is False:
        print("⚠ Systemd linger is disabled (service may stop when you log out)")
        print("  Run: sudo loginctl enable-linger $USER")
    else:
        print(f"⚠ Could not verify systemd linger ({linger_detail})")
        print("  If you want the user service to survive logout, run:")
        print("  sudo loginctl enable-linger $USER")


def ensure_linger_enabled(service_label: str) -> None:
    from songshu_constants import is_termux

    if is_termux() or not is_linux():
        return

    import getpass

    username = getpass.getuser()
    linger_file = Path(f"/var/lib/systemd/linger/{username}")
    if linger_file.exists():
        print("✓ Systemd linger is enabled (service survives logout)")
        return

    linger_enabled, linger_detail = get_systemd_linger_status()
    if linger_enabled is True:
        print("✓ Systemd linger is enabled (service survives logout)")
        return

    if not shutil.which("loginctl"):
        _print_linger_enable_warning(service_label, username, linger_detail or "loginctl not found")
        return

    print(f"Enabling linger so the {service_label} survives SSH logout...")
    try:
        result = subprocess.run(
            ["loginctl", "enable-linger", username],
            capture_output=True,
            text=True,
            check=False,
            timeout=30,
        )
    except Exception as e:
        _print_linger_enable_warning(service_label, username, str(e))
        return

    if result.returncode == 0:
        print(f"✓ Linger enabled — {service_label} will persist after logout")
        return

    detail = (result.stderr or result.stdout or f"exit {result.returncode}").strip()
    _print_linger_enable_warning(service_label, username, detail or linger_detail)


def _print_linger_enable_warning(service_label: str, username: str, detail: str | None = None) -> None:
    print()
    print(f"⚠ Linger not enabled — {service_label} may stop when you close this terminal.")
    if detail:
        print(f"  Auto-enable failed: {detail}")
    print()
    print("  On headless servers (VPS, cloud instances) run:")
    print(f"    sudo loginctl enable-linger {username}")
    print()


def select_systemd_scope(service_name: str, system: bool = False) -> bool:
    if system:
        return True
    return (
        get_systemd_unit_path(service_name, system=True).exists()
        and not get_systemd_unit_path(service_name, system=False).exists()
    )


def require_root_for_system_service(service_label: str, action: str) -> None:
    if os.geteuid() != 0:
        raise SystemScopeRequiresRootError(
            f"System {service_label} {action} requires root. Re-run with sudo.",
            action,
        )


def system_service_identity(
    service_label: str,
    run_as_user: str | None = None,
) -> tuple[str, str, str]:
    import getpass
    import grp
    import pwd

    username = (
        run_as_user
        or os.getenv("SUDO_USER")
        or os.getenv("USER")
        or os.getenv("LOGNAME")
        or getpass.getuser()
    ).strip()
    if not username:
        raise ValueError(f"Could not determine which user the {service_label} service should run as")
    if username == "root" and not run_as_user:
        raise ValueError(
            f"Refusing to install the {service_label} system service as root; "
            "pass --run-as-user root to override (e.g. in LXC containers)"
        )
    if username == "root":
        print(f"⚠ Installing {service_label} service to run as root.")
        print("  This is fine for LXC/container environments but not recommended on bare-metal hosts.")

    try:
        user_info = pwd.getpwnam(username)
    except KeyError as e:
        raise ValueError(f"Unknown user: {username}") from e

    group_name = grp.getgrgid(user_info.pw_gid).gr_name
    return username, group_name, user_info.pw_dir


def default_system_service_user() -> str | None:
    for candidate in (os.getenv("SUDO_USER"), os.getenv("USER"), os.getenv("LOGNAME")):
        if candidate and candidate.strip() and candidate.strip() != "root":
            return candidate.strip()
    return None


def build_user_local_paths(home: Path, path_entries: list[str]) -> list[str]:
    candidates = [
        str(home / ".local" / "bin"),
        str(home / ".cargo" / "bin"),
        str(home / "go" / "bin"),
        str(home / ".npm-global" / "bin"),
    ]
    return [p for p in candidates if p not in path_entries and Path(p).exists()]


def build_wsl_interop_paths(path_entries: list[str]) -> list[str]:
    from songshu_constants import is_wsl

    if not is_wsl():
        return []

    candidates: list[str] = []
    for entry in os.environ.get("PATH", "").split(os.pathsep):
        if entry.startswith("/mnt/"):
            candidates.append(entry)

    for executable in ("powershell.exe", "cmd.exe", "explorer.exe", "wsl.exe"):
        resolved = shutil.which(executable)
        if resolved:
            candidates.append(str(Path(resolved).parent))

    for entry in (
        "/mnt/c/WINDOWS/system32",
        "/mnt/c/WINDOWS",
        "/mnt/c/WINDOWS/System32/Wbem",
        "/mnt/c/WINDOWS/System32/WindowsPowerShell/v1.0/",
        "/mnt/c/WINDOWS/System32/OpenSSH/",
    ):
        if Path(entry).exists():
            candidates.append(entry)

    result: list[str] = []
    seen = set(path_entries)
    for entry in candidates:
        if entry and entry not in seen:
            seen.add(entry)
            result.append(entry)
    return result


def remap_path_for_user(path: str, target_home_dir: str) -> str:
    current_home = Path.home()
    p = Path(path).expanduser()
    try:
        relative = p.relative_to(current_home)
        return str(Path(target_home_dir) / relative)
    except ValueError:
        return str(p)


def songshu_home_for_target_user(
    *,
    current_songshu_home: Path,
    default_home: Path,
    target_home_dir: str,
) -> str:
    current = current_songshu_home.resolve()
    default = default_home.resolve()

    if current == default:
        return str(Path(target_home_dir) / ".songshu")

    try:
        relative = current.relative_to(default)
        return str(Path(target_home_dir) / ".songshu" / relative)
    except ValueError:
        return str(current)


def detect_venv_dir(project_root: Path = PROJECT_ROOT) -> Path | None:
    if sys.prefix != sys.base_prefix:
        venv = Path(sys.prefix)
        if venv.is_dir():
            return venv

    virtual_env = os.environ.get("VIRTUAL_ENV")
    if virtual_env:
        venv = Path(virtual_env)
        if venv.is_dir():
            return venv

    for candidate in (".venv", "venv"):
        venv = project_root / candidate
        if venv.is_dir():
            return venv

    return None


def get_python_path(project_root: Path = PROJECT_ROOT) -> str:
    venv = detect_venv_dir(project_root)
    if venv is not None:
        venv_python = venv / ("Scripts/python.exe" if is_windows() else "bin/python")
        if venv_python.exists():
            return str(venv_python)
    return sys.executable


def build_service_path_dirs(
    *,
    project_root: Path = PROJECT_ROOT,
    songshu_home: Path | None = None,
) -> list[str]:
    def safe_is_dir(p: Path) -> bool:
        try:
            return p.is_dir()
        except OSError:
            return False

    candidates: list[str] = []

    venv_bin = project_root / "venv" / "bin"
    if safe_is_dir(venv_bin):
        candidates.append(str(venv_bin))
    elif sys.prefix != sys.base_prefix:
        candidates.append(str(Path(sys.prefix) / "bin"))

    node_bin = project_root / "node_modules" / ".bin"
    if safe_is_dir(node_bin):
        candidates.append(str(node_bin))

    if songshu_home is not None:
        home_node = songshu_home / "node" / "bin"
        if safe_is_dir(home_node):
            candidates.append(str(home_node))
        home_nm = songshu_home / "node_modules" / ".bin"
        if safe_is_dir(home_nm):
            candidates.append(str(home_nm))

    return candidates


def deploy_template_path(template_name: str) -> Path:
    return PROJECT_ROOT / "deploy" / template_name


def substitute_template(template: str, values: dict[str, str]) -> str:
    rendered = template
    for key, value in values.items():
        rendered = rendered.replace(f"@{key}@", value)
    return rendered


def render_unit_template(
    template_name: str,
    values: dict[str, str],
    *,
    fallback_template: str,
) -> str:
    template_path = deploy_template_path(template_name)
    if template_path.exists():
        template = template_path.read_text(encoding="utf-8")
    else:
        template = fallback_template
    return substitute_template(template, values)
