"""Tests for the Fengniao API gateway provider profile.

The gateway is special because one ``ProviderProfile`` fronts two wire
protocols (``anthropic_messages`` for claude-*, ``codex_responses`` for
gpt-*).  The profile itself stays declarative — the per-model dispatch
lives in ``songshu_cli.models.fengniao_model_api_mode`` — but a handful
of metadata fields need to stay pinned so plugin discovery, picker
fallback, and env-var auto-pickup all keep working.
"""

from __future__ import annotations

import pytest


@pytest.fixture
def fengniao_profile():
    """Resolve the registered Fengniao API profile via the public registry."""
    import model_tools  # noqa: F401 — triggers plugin discovery
    import providers

    profile = providers.get_provider_profile("fengniao")
    assert profile is not None, "fengniao provider profile must be registered"
    return profile


class TestFengniaoProfile:
    def test_identity(self, fengniao_profile):
        assert fengniao_profile.name == "fengniao"
        assert "蜂鸟" in fengniao_profile.aliases
        assert "fengniao-api" in fengniao_profile.aliases

    def test_alias_resolution(self):
        """Picker / config can refer to the gateway by its aliases too."""
        import model_tools  # noqa: F401
        import providers

        by_chinese = providers.get_provider_profile("蜂鸟")
        assert by_chinese is not None
        assert by_chinese.name == "fengniao"

        by_long = providers.get_provider_profile("fengniao-api")
        assert by_long is not None
        assert by_long.name == "fengniao"

    def test_env_var_and_base_url(self, fengniao_profile):
        # Intentionally distinct from any other tool's API key env vars so
        # users with multiple ZhenGuo-gateway clients (Codex CLI, lawyer-app,
        # etc.) can set independent agent-side credentials.
        assert fengniao_profile.env_vars == ("FENGNIAO_API_KEY",)
        assert fengniao_profile.base_url == "https://api.zhenguo.ai"

    def test_fallback_models(self, fengniao_profile):
        """Static picker fallback covers both gateway transports."""
        assert "claude-opus-4-7" in fengniao_profile.fallback_models
        assert "gpt-5.5" in fengniao_profile.fallback_models

    def test_fetch_models_is_noop(self, fengniao_profile):
        """The gateway is not guaranteed to expose /v1/models; do not probe.

        Returning ``None`` makes the picker fall back to the static
        ``_PROVIDER_MODELS["fengniao"]`` list, and keeps doctor from
        emitting a spurious 404 against a non-existent catalog endpoint.
        """
        assert fengniao_profile.fetch_models(api_key="dummy") is None
        assert fengniao_profile.fetch_models(api_key=None) is None

    def test_health_check_disabled(self, fengniao_profile):
        """Doctor must skip the /models probe — see fetch_models rationale."""
        assert fengniao_profile.supports_health_check is False

    def test_listed_in_curated_provider_models(self):
        """The CLI picker reads from ``_PROVIDER_MODELS``; the entry must exist."""
        from songshu_cli.models import _PROVIDER_MODELS

        assert "fengniao" in _PROVIDER_MODELS
        models = _PROVIDER_MODELS["fengniao"]
        assert "claude-opus-4-7" in models
        assert "gpt-5.5" in models
