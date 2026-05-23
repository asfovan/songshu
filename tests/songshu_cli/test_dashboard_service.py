"""Tests for dashboard systemd service helpers."""

import os
from pathlib import Path
from types import SimpleNamespace

import pytest

import songshu_cli.dashboard_service as dashboard_service


class TestDashboardSystemdUnit:
    def test_user_unit_binds_loopback_and_sets_dashboard_env(self, monkeypatch, tmp_path):
        monkeypatch.setattr(dashboard_service, "get_python_path", lambda: "/opt/songshu/.venv/bin/python")
        monkeypatch.setattr(dashboard_service, "_detect_venv_dir", lambda: tmp_path / ".venv")
        monkeypatch.setattr(dashboard_service, "_build_service_path_dirs", lambda: [])
        monkeypatch.setattr(dashboard_service.shutil, "which", lambda cmd: None)
        monkeypatch.setattr(dashboard_service, "_build_user_local_paths", lambda home, existing: [])
        monkeypatch.setattr(dashboard_service, "_build_wsl_interop_paths", lambda existing: [])
        monkeypatch.setattr(
            dashboard_service,
            "get_songshu_home",
            lambda: tmp_path / ".songshu",
        )

        unit = dashboard_service.generate_systemd_unit(system=False)

        assert "Description=Songshu Dashboard - Web UI" in unit
        assert "ExecStart=/opt/songshu/.venv/bin/python -m songshu_cli.main dashboard --port 9119 --host 127.0.0.1 --no-open --skip-build" in unit
        assert "Environment=\"SONGSHU_HOME=" in unit
        assert "Environment=\"UV_NO_CONFIG=1\"" in unit
        assert "Environment=\"SONGSHU_DASHBOARD_REQUIRE_TOKEN=1\"" in unit
        assert "Restart=always" in unit
        assert "RestartSec=3" in unit
        assert "--host 0.0.0.0" not in unit
        assert "WantedBy=default.target" in unit

    def test_system_unit_runs_as_target_user(self, monkeypatch, tmp_path):
        monkeypatch.setattr(dashboard_service, "get_python_path", lambda: "/root/.local/bin/python")
        monkeypatch.setattr(dashboard_service, "_detect_venv_dir", lambda: tmp_path / ".venv")
        monkeypatch.setattr(dashboard_service, "_build_service_path_dirs", lambda: [])
        monkeypatch.setattr(dashboard_service.shutil, "which", lambda cmd: None)
        monkeypatch.setattr(dashboard_service, "_build_user_local_paths", lambda home, existing: [])
        monkeypatch.setattr(dashboard_service, "_build_wsl_interop_paths", lambda existing: [])
        monkeypatch.setattr(
            dashboard_service,
            "_system_service_identity",
            lambda run_as_user=None: ("alice", "alice", "/home/alice"),
        )
        monkeypatch.setattr(
            dashboard_service,
            "_songshu_home_for_target_user",
            lambda home: "/home/alice/.songshu",
        )
        monkeypatch.setattr(
            dashboard_service,
            "_remap_path_for_user",
            lambda path, home: path.replace("/root", home),
        )

        unit = dashboard_service.generate_systemd_unit(system=True, run_as_user="alice")

        assert "User=alice" in unit
        assert "Group=alice" in unit
        assert "Environment=\"HOME=/home/alice\"" in unit
        assert "Environment=\"SONGSHU_HOME=/home/alice/.songshu\"" in unit
        assert "WantedBy=multi-user.target" in unit

    def test_refuses_public_bind_for_service(self):
        with pytest.raises(ValueError, match="loopback"):
            dashboard_service.generate_systemd_unit(host="0.0.0.0")


class TestDashboardSystemdInstall:
    def test_install_writes_unit_and_enables_service(self, monkeypatch, tmp_path, capsys):
        unit_path = tmp_path / "systemd" / "user" / "songshu-dashboard.service"
        calls = []

        monkeypatch.setattr(
            dashboard_service,
            "get_systemd_unit_path",
            lambda system=False: unit_path,
        )
        monkeypatch.setattr(
            dashboard_service,
            "generate_systemd_unit",
            lambda system=False, run_as_user=None: "new unit\n",
        )
        monkeypatch.setattr(
            dashboard_service,
            "_run_systemctl",
            lambda args, **kwargs: calls.append((args, kwargs)) or SimpleNamespace(returncode=0, stdout="", stderr=""),
        )
        monkeypatch.setattr(
            dashboard_service.systemd_utils,
            "ensure_linger_enabled",
            lambda label: calls.append(("linger", label)),
        )
        monkeypatch.setattr(
            dashboard_service.systemd_utils,
            "preflight_user_systemd",
            lambda **kwargs: None,
        )

        dashboard_service.systemd_install(force=False)

        assert unit_path.read_text(encoding="utf-8") == "new unit\n"
        assert calls[0][0] == ["daemon-reload"]
        assert calls[1][0] == ["enable", dashboard_service.get_service_name()]
        assert calls[2] == ("linger", "dashboard service")
        assert "dashboard service installed and enabled" in capsys.readouterr().out

    def test_install_runs_preflight_before_systemctl_calls(self, monkeypatch, tmp_path):
        """User-scope install must preflight the D-Bus session before running
        ``systemctl --user enable``; otherwise a WSL2 shell in the wrong mount
        namespace gets a raw CalledProcessError instead of actionable guidance.
        """
        unit_path = tmp_path / "songshu-dashboard.service"
        ordering: list[str] = []

        monkeypatch.setattr(dashboard_service, "get_systemd_unit_path", lambda system=False: unit_path)
        monkeypatch.setattr(dashboard_service, "_ensure_web_dist_built", lambda: True)
        monkeypatch.setattr(dashboard_service, "generate_systemd_unit", lambda system=False, run_as_user=None: "unit\n")
        monkeypatch.setattr(
            dashboard_service.systemd_utils,
            "ensure_linger_enabled",
            lambda label: None,
        )

        def fake_preflight(**kwargs):
            ordering.append("preflight")
            raise dashboard_service.UserSystemdUnavailableError("dbus unreachable")

        def fake_run(args, **kwargs):
            ordering.append(f"systemctl:{args[0]}")
            return SimpleNamespace(returncode=0, stdout="", stderr="")

        monkeypatch.setattr(dashboard_service.systemd_utils, "preflight_user_systemd", fake_preflight)
        monkeypatch.setattr(dashboard_service, "_run_systemctl", fake_run)

        with pytest.raises(dashboard_service.UserSystemdUnavailableError):
            dashboard_service.systemd_install(force=False)

        assert ordering == ["preflight"]
        assert not unit_path.exists(), "Unit file should not be written when preflight fails"

    def test_install_current_unit_does_not_require_user_bus(self, monkeypatch, tmp_path, capsys):
        unit_path = tmp_path / "songshu-dashboard.service"
        unit_path.write_text("current unit\n", encoding="utf-8")

        monkeypatch.setattr(dashboard_service, "get_systemd_unit_path", lambda system=False: unit_path)
        monkeypatch.setattr(dashboard_service, "systemd_unit_is_current", lambda system=False: True)
        monkeypatch.setattr(
            dashboard_service.systemd_utils,
            "preflight_user_systemd",
            lambda **kwargs: (_ for _ in ()).throw(dashboard_service.UserSystemdUnavailableError("dbus unreachable")),
        )

        dashboard_service.systemd_install(force=False)

        out = capsys.readouterr().out
        assert "Service already installed" in out

    def test_start_refreshes_before_systemctl_start(self, monkeypatch, tmp_path):
        unit_path = tmp_path / "songshu-dashboard.service"
        unit_path.write_text("unit\n", encoding="utf-8")
        calls = []

        monkeypatch.setattr(dashboard_service, "get_systemd_unit_path", lambda system=False: unit_path)
        monkeypatch.setattr(dashboard_service, "_select_systemd_scope", lambda system=False: False)
        monkeypatch.setattr(
            dashboard_service.systemd_utils,
            "preflight_user_systemd",
            lambda **kwargs: calls.append(("preflight", kwargs)),
        )
        monkeypatch.setattr(
            dashboard_service,
            "refresh_systemd_unit_if_needed",
            lambda system=False: calls.append(("refresh", system)) or False,
        )
        monkeypatch.setattr(
            dashboard_service,
            "_run_systemctl",
            lambda args, **kwargs: calls.append((args, kwargs)) or SimpleNamespace(returncode=0, stdout="", stderr=""),
        )

        dashboard_service.systemd_start()

        assert calls[0][0] == "preflight"
        assert calls[1] == ("refresh", False)
        assert calls[2][0] == ["start", dashboard_service.get_service_name()]

    def test_status_degrades_when_user_dbus_unreachable(self, monkeypatch, tmp_path, capsys):
        """`songshu dashboard status` must not abort when user D-Bus is unreachable.

        Same contract as the gateway: status is a read-only diagnostic and
        must always print something useful, even from a WSL2 shell that can't
        reach `systemd --user`.
        """
        unit_path = tmp_path / "songshu-dashboard.service"
        unit_path.write_text("unit\n", encoding="utf-8")

        monkeypatch.setattr(dashboard_service, "get_systemd_unit_path", lambda system=False: unit_path)
        monkeypatch.setattr(
            dashboard_service.systemd_utils,
            "describe_user_systemd_unreachable",
            lambda: ("User D-Bus not reachable from this shell.", "  fix-this-shell"),
        )
        monkeypatch.setattr(dashboard_service, "_scan_dashboard_pids_via_proc", lambda: [9999])
        monkeypatch.setattr(
            dashboard_service.systemd_utils,
            "get_systemd_linger_status",
            lambda: (True, ""),
        )
        monkeypatch.setattr(
            dashboard_service,
            "_run_systemctl",
            lambda *args, **kwargs: pytest.fail(
                "systemctl must not be called in degraded status"
            ),
        )

        dashboard_service.systemd_status()

        out = capsys.readouterr().out
        assert "User D-Bus not reachable from this shell." in out
        assert "fix-this-shell" in out
        assert "9999" in out
        assert "linger is enabled" in out

    def test_scan_dashboard_pids_skips_status_command_cmdline(self, monkeypatch, tmp_path):
        """The /proc scanner must not race against its own subprocess fork.

        Reading `/proc/PID/cmdline` directly avoids the well-known race in the
        ps-based `_find_stale_dashboard_pids`, where a subprocess forks (still
        holding the parent's cmdline) before exec'ing into ps and gets reported
        as a stale dashboard. This test stages /proc entries that simulate that
        race and confirms only the genuine dashboard process is returned.
        """
        proc_root = tmp_path / "proc"
        proc_root.mkdir()
        self_pid = os.getpid()
        parent_pid = os.getppid()

        def write_cmdline(pid: int, args: list[str]) -> None:
            d = proc_root / str(pid)
            d.mkdir()
            (d / "cmdline").write_bytes(b"\x00".join(a.encode() for a in args) + b"\x00")

        # Self and parent must be excluded even when their cmdline matches.
        write_cmdline(self_pid, ["python", "-m", "songshu_cli.main", "dashboard", "status"])
        write_cmdline(parent_pid, ["python", "-m", "songshu_cli.main", "dashboard", "status"])
        # A genuine running dashboard.
        write_cmdline(31337, ["python", "-m", "songshu_cli.main", "dashboard", "--port", "9119"])
        # An unrelated process must not match.
        write_cmdline(31338, ["bash", "-c", "echo dashboard"])

        # Capture originals BEFORE patching to avoid the patched callables
        # recursing into themselves.
        real_scandir = os.scandir
        real_open = open

        def fake_scandir(path):
            assert path == "/proc"
            return real_scandir(proc_root)

        def fake_open(path, mode="rb", *args, **kwargs):
            path_str = str(path)
            if path_str.startswith("/proc/"):
                real = proc_root / Path(path_str).relative_to("/proc")
                return real_open(real, mode, *args, **kwargs)
            return real_open(path, mode, *args, **kwargs)

        monkeypatch.setattr(dashboard_service.os, "scandir", fake_scandir)
        monkeypatch.setattr("builtins.open", fake_open)

        result = dashboard_service._scan_dashboard_pids_via_proc()
        assert result == [31337]
