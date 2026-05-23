"""Systemd template/runtime consistency tests."""

from pathlib import Path

import songshu_cli._systemd as systemd_utils
import songshu_cli.dashboard_service as dashboard_service
import songshu_cli.gateway as gateway_cli


def test_gateway_template_matches_runtime_fallback(monkeypatch, tmp_path):
    assert systemd_utils.deploy_template_path("songshu-gateway.service.template").exists()

    with_template = gateway_cli.generate_systemd_unit(system=False)
    monkeypatch.setattr(
        systemd_utils,
        "deploy_template_path",
        lambda name: tmp_path / "missing" / name,
    )
    fallback = gateway_cli.generate_systemd_unit(system=False)

    assert systemd_utils.normalize_service_definition(with_template) == (
        systemd_utils.normalize_service_definition(fallback)
    )


def test_dashboard_template_matches_runtime_fallback(monkeypatch, tmp_path):
    assert systemd_utils.deploy_template_path("songshu-dashboard.service.template").exists()

    with_template = dashboard_service.generate_systemd_unit(system=False)
    monkeypatch.setattr(
        systemd_utils,
        "deploy_template_path",
        lambda name: tmp_path / "missing" / name,
    )
    fallback = dashboard_service.generate_systemd_unit(system=False)

    assert systemd_utils.normalize_service_definition(with_template) == (
        systemd_utils.normalize_service_definition(fallback)
    )


def test_systemd_unit_normalization_ignores_volatile_path():
    first = """
[Service]
ExecStart=/opt/songshu/venv/bin/python -m songshu_cli.main gateway run --replace
Environment="PATH=/opt/songshu/venv/bin:/usr/bin:/mnt/c/Windows/system32"
Environment="SONGSHU_HOME=/home/alice/.songshu"
"""
    second = """
[Service]
ExecStart=/opt/songshu/venv/bin/python -m songshu_cli.main gateway run --replace
Environment="PATH=/opt/songshu/venv/bin:/usr/bin:/mnt/c/WINDOWS/system32:/tmp/custom"
Environment="SONGSHU_HOME=/home/alice/.songshu"
"""

    assert systemd_utils.normalize_service_definition(first) == (
        systemd_utils.normalize_service_definition(second)
    )


def test_templates_keep_dashboard_loopback_only():
    template = Path("deploy/songshu-dashboard.service.template").read_text(encoding="utf-8")
    assert "--host @HOST@" in template

    unit = dashboard_service.generate_systemd_unit(system=False)
    assert "--host 127.0.0.1" in unit
    assert "--host 0.0.0.0" not in unit
