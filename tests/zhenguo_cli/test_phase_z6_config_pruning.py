"""Phase Z6 — config schema convergence regression tests.

Covers the Z6 deliverables that the rest of the test suite does not
already gate:

  * ``bedrock`` block is gone from ``DEFAULT_CONFIG`` (Z3 deleted the
    provider plugin; Z6 deletes the config schema that referenced it).
  * Bedrock-owned AWS env prompts are gone from ``OPTIONAL_ENV_VARS``.
  * IRC env vars are no longer hardcoded in ``OPTIONAL_ENV_VARS`` /
    ``_EXTRA_ENV_KEYS`` but are still surfaced at runtime via the
    bundled platform-plugin manifest injector
    (``plugins/platforms/irc/plugin.yaml``).
  * ``_config_version`` has been bumped to 24.
  * ``migrate_config`` (23 → 24) drops the dead ``bedrock`` top-level
    key from an existing user config.yaml.
  * Generated config comments no longer advertise the removed Bedrock
    provider.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict
from unittest.mock import patch

import yaml

from zhenguo_cli import config as cfgmod
from zhenguo_cli.config import (
    DEFAULT_CONFIG,
    OPTIONAL_ENV_VARS,
    _EXTRA_ENV_KEYS,
)


# ── DEFAULT_CONFIG ──────────────────────────────────────────────────────────


def test_bedrock_block_removed_from_default_config():
    """Z3 pruned the bedrock provider plugin; Z6 prunes its config schema."""
    assert "bedrock" not in DEFAULT_CONFIG, (
        "Z6: bedrock block should be removed from DEFAULT_CONFIG. "
        "If something needs it, add it back behind an opt-in provider plugin."
    )


def test_config_version_bumped_to_24():
    """Z6 bumps _config_version to 24 to drive the bedrock-stripping migration."""
    assert DEFAULT_CONFIG["_config_version"] == 24


def test_bedrock_aws_env_prompts_removed_from_optional_env_vars():
    """Z6 must not keep setup/dashboard prompts for the removed Bedrock provider."""
    leaked = [k for k in ("AWS_REGION", "AWS_PROFILE") if k in OPTIONAL_ENV_VARS]
    assert leaked == [], (
        "Bedrock-owned AWS env prompts should not remain in OPTIONAL_ENV_VARS "
        f"after the Bedrock provider was removed. Leaked keys: {leaked}"
    )


# ── OPTIONAL_ENV_VARS / _EXTRA_ENV_KEYS ─────────────────────────────────────


_IRC_PLUGIN_REQUIRED = ("IRC_SERVER", "IRC_CHANNEL", "IRC_NICKNAME")
_IRC_PLUGIN_OPTIONAL = (
    "IRC_PORT",
    "IRC_USE_TLS",
    "IRC_SERVER_PASSWORD",
    "IRC_NICKSERV_PASSWORD",
    "IRC_ALLOWED_USERS",
    "IRC_ALLOW_ALL_USERS",
    "IRC_HOME_CHANNEL",
    "IRC_HOME_CHANNEL_NAME",
)


def test_irc_env_no_longer_hardcoded_in_extra_keys():
    """_EXTRA_ENV_KEYS should no longer enumerate IRC_* — plugin owns them now."""
    leaked = [k for k in _EXTRA_ENV_KEYS if k.startswith("IRC_")]
    assert leaked == [], (
        f"Z6: IRC_* should not be in _EXTRA_ENV_KEYS — plugin manifest is the "
        f"single source of truth. Leaked keys: {leaked}"
    )


def test_irc_env_still_visible_via_plugin_injection():
    """Removing the hardcoded entries must not regress IRC visibility in
    `hermes config` / setup flows — the plugin-manifest injector covers them."""
    for name in _IRC_PLUGIN_REQUIRED + _IRC_PLUGIN_OPTIONAL:
        assert name in OPTIONAL_ENV_VARS, (
            f"{name} should be surfaced by _inject_platform_plugin_env_vars() "
            f"from plugins/platforms/irc/plugin.yaml. Got: keys missing in "
            f"OPTIONAL_ENV_VARS."
        )


def test_irc_env_injected_with_messaging_category():
    """Plugin injector should categorise IRC vars under 'messaging' so the
    dashboard settings page groups them with Telegram/Feishu/WeCom."""
    for name in _IRC_PLUGIN_REQUIRED:
        entry = OPTIONAL_ENV_VARS[name]
        assert entry.get("category") == "messaging", (
            f"{name} should land in the messaging category (got {entry.get('category')!r}). "
            f"Plugin manifest default in zhenguo_cli/config.py:_inject_platform_plugin_env_vars."
        )


def test_irc_password_fields_marked_secret():
    """The injector heuristic must classify IRC password vars as secrets."""
    for name in ("IRC_SERVER_PASSWORD", "IRC_NICKSERV_PASSWORD"):
        entry = OPTIONAL_ENV_VARS[name]
        assert entry["password"] is True, (
            f"{name} must be marked password=True so the UI masks input."
        )


# ── Migration 23 → 24 ───────────────────────────────────────────────────────


def _patch_home(tmp_path: Path, monkeypatch) -> Path:
    """Point ZHENGUO_HOME (and HERMES_HOME) at a fresh tmp directory."""
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("ZHENGUO_HOME", str(home))
    monkeypatch.setenv("HERMES_HOME", str(home))
    # Invalidate any module-level home cache
    cfgmod._LOAD_CONFIG_CACHE.clear()
    cfgmod._RAW_CONFIG_CACHE.clear()
    return home


def test_migration_23_to_24_drops_bedrock_block(tmp_path, monkeypatch):
    """A user config.yaml carrying the legacy bedrock block gets it stripped."""
    home = _patch_home(tmp_path, monkeypatch)
    cfg_path = home / "config.yaml"

    user_cfg: Dict[str, Any] = {
        "_config_version": 23,
        "model": "deepseek/deepseek-chat",
        "bedrock": {
            "region": "us-east-1",
            "discovery": {"enabled": True},
        },
        "providers": {},
    }
    cfg_path.write_text(yaml.safe_dump(user_cfg), encoding="utf-8")

    cfgmod._LOAD_CONFIG_CACHE.clear()
    cfgmod._RAW_CONFIG_CACHE.clear()

    results = cfgmod.migrate_config(interactive=False, quiet=True)

    cfgmod._LOAD_CONFIG_CACHE.clear()
    cfgmod._RAW_CONFIG_CACHE.clear()
    on_disk = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))

    assert "bedrock" not in on_disk, (
        "Z6 migration 23→24 should remove the bedrock top-level key. "
        f"On-disk config still has it: keys={list(on_disk.keys())}"
    )
    assert on_disk.get("_config_version") == 24
    assert any(
        "Z6" in entry and "bedrock" in entry
        for entry in results.get("config_added", [])
    ), (
        "Migration must record the Z6 bedrock removal in results['config_added'] "
        f"so doctor/audit surfaces it. Got: {results.get('config_added')}"
    )


def test_migration_23_to_24_idempotent_without_bedrock(tmp_path, monkeypatch):
    """If the user has no bedrock block, the 23→24 step is a no-op apart from
    the version bump — it must not invent fields or churn the file."""
    home = _patch_home(tmp_path, monkeypatch)
    cfg_path = home / "config.yaml"

    user_cfg: Dict[str, Any] = {
        "_config_version": 23,
        "model": "deepseek/deepseek-chat",
        "providers": {},
    }
    cfg_path.write_text(yaml.safe_dump(user_cfg), encoding="utf-8")

    cfgmod._LOAD_CONFIG_CACHE.clear()
    cfgmod._RAW_CONFIG_CACHE.clear()

    cfgmod.migrate_config(interactive=False, quiet=True)

    cfgmod._LOAD_CONFIG_CACHE.clear()
    cfgmod._RAW_CONFIG_CACHE.clear()
    on_disk = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))

    assert "bedrock" not in on_disk
    assert on_disk.get("_config_version") == 24


# ── /api/config/schema (dashboard) ──────────────────────────────────────────


def test_dashboard_schema_has_no_bedrock_fields():
    """The dashboard settings page is built from DEFAULT_CONFIG; ensure no
    ``bedrock.*`` dotted path survives the schema build."""
    from zhenguo_cli.web_server import CONFIG_SCHEMA

    leaked = [k for k in CONFIG_SCHEMA if k.startswith("bedrock.")]
    assert leaked == [], (
        f"/api/config/schema must not expose bedrock.* fields after Z6. "
        f"Leaked keys: {leaked}"
    )


def test_generated_config_comments_do_not_advertise_bedrock_provider():
    """save_config() should not write commented examples for removed providers."""
    from zhenguo_cli.config import _COMMENTED_SECTIONS, _FALLBACK_COMMENT

    combined = f"{_FALLBACK_COMMENT}\n{_COMMENTED_SECTIONS}".lower()
    assert "bedrock" not in combined
