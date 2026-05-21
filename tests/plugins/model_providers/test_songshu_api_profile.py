"""Tests for the Songshu API gateway provider profile.

The gateway is special because one ``ProviderProfile`` fronts two wire
protocols (``anthropic_messages`` for claude-*, ``codex_responses`` for
gpt-*).  The profile itself stays declarative — the per-model dispatch
lives in ``songshu_cli.models.songshu_api_model_api_mode`` — but a handful
of metadata fields need to stay pinned so plugin discovery, picker
fallback, and env-var auto-pickup all keep working.
"""

from __future__ import annotations

import pytest


@pytest.fixture
def songshu_profile():
    """Resolve the registered Songshu API profile via the public registry."""
    import model_tools  # noqa: F401 — triggers plugin discovery
    import providers

    profile = providers.get_provider_profile("songshu-api")
    assert profile is not None, "songshu-api provider profile must be registered"
    return profile


class TestSongshuApiProfile:
    def test_identity(self, songshu_profile):
        assert songshu_profile.name == "songshu-api"
        assert "songshu" in songshu_profile.aliases
        assert "榛果" in songshu_profile.aliases

    def test_alias_resolution(self):
        """Picker / config can refer to the gateway by its aliases too."""
        import model_tools  # noqa: F401
        import providers

        by_alias = providers.get_provider_profile("songshu")
        assert by_alias is not None
        assert by_alias.name == "songshu-api"

        by_chinese = providers.get_provider_profile("榛果")
        assert by_chinese is not None
        assert by_chinese.name == "songshu-api"

    def test_env_var_and_base_url(self, songshu_profile):
        # Intentionally distinct from any other tool's "SONGSHU_API_KEY" so
        # users with multiple Songshu-gateway clients (Codex CLI, lawyer-app,
        # etc.) can set independent agent-side credentials.
        assert songshu_profile.env_vars == ("SONGSHU_AGENT_API_KEY",)
        assert songshu_profile.base_url == "https://api.zhenguo.ai"

    def test_fallback_models(self, songshu_profile):
        """Static picker fallback covers both gateway transports."""
        assert "claude-opus-4-7" in songshu_profile.fallback_models
        assert "gpt-5.5" in songshu_profile.fallback_models

    def test_fetch_models_is_noop(self, songshu_profile):
        """The gateway is not guaranteed to expose /v1/models; do not probe.

        Returning ``None`` makes the picker fall back to the static
        ``_PROVIDER_MODELS["songshu-api"]`` list, and keeps doctor from
        emitting a spurious 404 against a non-existent catalog endpoint.
        """
        assert songshu_profile.fetch_models(api_key="dummy") is None
        assert songshu_profile.fetch_models(api_key=None) is None

    def test_health_check_disabled(self, songshu_profile):
        """Doctor must skip the /models probe — see fetch_models rationale."""
        assert songshu_profile.supports_health_check is False

    def test_listed_in_curated_provider_models(self):
        """The CLI picker reads from ``_PROVIDER_MODELS``; the entry must exist."""
        from songshu_cli.models import _PROVIDER_MODELS

        assert "songshu-api" in _PROVIDER_MODELS
        models = _PROVIDER_MODELS["songshu-api"]
        assert "claude-opus-4-7" in models
        assert "gpt-5.5" in models
