"""Tests for the Songshu API gateway provider profile.

The gateway is special because one ``ProviderProfile`` fronts two wire
protocols (``anthropic_messages`` for claude-*, ``codex_responses`` for
gpt-*).  The profile itself stays declarative — the per-model dispatch
lives in ``zhenguo_cli.models.zhenguo_api_model_api_mode`` — but a handful
of metadata fields need to stay pinned so plugin discovery, picker
fallback, and env-var auto-pickup all keep working.
"""

from __future__ import annotations

import pytest


@pytest.fixture
def zhenguo_profile():
    """Resolve the registered Songshu API profile via the public registry."""
    import model_tools  # noqa: F401 — triggers plugin discovery
    import providers

    profile = providers.get_provider_profile("zhenguo-api")
    assert profile is not None, "zhenguo-api provider profile must be registered"
    return profile


class TestZhenguoApiProfile:
    def test_identity(self, zhenguo_profile):
        assert zhenguo_profile.name == "zhenguo-api"
        assert "zhenguo" in zhenguo_profile.aliases
        assert "榛果" in zhenguo_profile.aliases

    def test_alias_resolution(self):
        """Picker / config can refer to the gateway by its aliases too."""
        import model_tools  # noqa: F401
        import providers

        by_alias = providers.get_provider_profile("zhenguo")
        assert by_alias is not None
        assert by_alias.name == "zhenguo-api"

        by_chinese = providers.get_provider_profile("榛果")
        assert by_chinese is not None
        assert by_chinese.name == "zhenguo-api"

    def test_env_var_and_base_url(self, zhenguo_profile):
        # Intentionally distinct from any other tool's "ZHENGUO_API_KEY" so
        # users with multiple Songshu-gateway clients (Codex CLI, lawyer-app,
        # etc.) can set independent agent-side credentials.
        assert zhenguo_profile.env_vars == ("ZHENGUO_AGENT_API_KEY",)
        assert zhenguo_profile.base_url == "https://api.zhenguo.ai"

    def test_fallback_models(self, zhenguo_profile):
        """Static picker fallback covers both gateway transports."""
        assert "claude-opus-4-7" in zhenguo_profile.fallback_models
        assert "gpt-5.5" in zhenguo_profile.fallback_models

    def test_fetch_models_is_noop(self, zhenguo_profile):
        """The gateway is not guaranteed to expose /v1/models; do not probe.

        Returning ``None`` makes the picker fall back to the static
        ``_PROVIDER_MODELS["zhenguo-api"]`` list, and keeps doctor from
        emitting a spurious 404 against a non-existent catalog endpoint.
        """
        assert zhenguo_profile.fetch_models(api_key="dummy") is None
        assert zhenguo_profile.fetch_models(api_key=None) is None

    def test_health_check_disabled(self, zhenguo_profile):
        """Doctor must skip the /models probe — see fetch_models rationale."""
        assert zhenguo_profile.supports_health_check is False

    def test_listed_in_curated_provider_models(self):
        """The CLI picker reads from ``_PROVIDER_MODELS``; the entry must exist."""
        from zhenguo_cli.models import _PROVIDER_MODELS

        assert "zhenguo-api" in _PROVIDER_MODELS
        models = _PROVIDER_MODELS["zhenguo-api"]
        assert "claude-opus-4-7" in models
        assert "gpt-5.5" in models
