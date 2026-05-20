"""Tests for dashboard systemd service helpers."""

from types import SimpleNamespace

import pytest

import zhenguo_cli.dashboard_service as dashboard_service


class TestDashboardSystemdUnit:
    def test_user_unit_binds_loopback_and_sets_dashboard_env(self, monkeypatch, tmp_path):
        monkeypatch.setattr(dashboard_service, "get_python_path", lambda: "/opt/zhenguo/.venv/bin/python")
        monkeypatch.setattr(dashboard_service, "_detect_venv_dir", lambda: tmp_path / ".venv")
        monkeypatch.setattr(dashboard_service, "_build_service_path_dirs", lambda: [])
        monkeypatch.setattr(dashboard_service.shutil, "which", lambda cmd: None)
        monkeypatch.setattr(dashboard_service, "_build_user_local_paths", lambda home, existing: [])
        monkeypatch.setattr(dashboard_service, "_build_wsl_interop_paths", lambda existing: [])
        monkeypatch.setattr(
            dashboard_service,
            "get_zhenguo_home",
            lambda: tmp_path / ".zhenguo",
        )

        unit = dashboard_service.generate_systemd_unit(system=False)

        assert "Description=Songshu Dashboard - Web UI" in unit
        assert "ExecStart=/opt/zhenguo/.venv/bin/python -m zhenguo_cli.main dashboard --port 9119 --host 127.0.0.1 --no-open --skip-build" in unit
        assert "Environment=\"ZHENGUO_HOME=" in unit
        assert "Environment=\"UV_NO_CONFIG=1\"" in unit
        assert "Environment=\"ZHENGUO_DASHBOARD_REQUIRE_TOKEN=1\"" in unit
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
            "_zhenguo_home_for_target_user",
            lambda home: "/home/alice/.zhenguo",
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
        assert "Environment=\"ZHENGUO_HOME=/home/alice/.zhenguo\"" in unit
        assert "WantedBy=multi-user.target" in unit

    def test_refuses_public_bind_for_service(self):
        with pytest.raises(ValueError, match="loopback"):
            dashboard_service.generate_systemd_unit(host="0.0.0.0")


class TestDashboardSystemdInstall:
    def test_install_writes_unit_and_enables_service(self, monkeypatch, tmp_path, capsys):
        unit_path = tmp_path / "systemd" / "user" / "zhenguo-dashboard.service"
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

        dashboard_service.systemd_install(force=False)

        assert unit_path.read_text(encoding="utf-8") == "new unit\n"
        assert calls[0][0] == ["daemon-reload"]
        assert calls[1][0] == ["enable", dashboard_service.get_service_name()]
        assert calls[2] == ("linger", "dashboard service")
        assert "dashboard service installed and enabled" in capsys.readouterr().out

    def test_start_refreshes_before_systemctl_start(self, monkeypatch, tmp_path):
        unit_path = tmp_path / "zhenguo-dashboard.service"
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
