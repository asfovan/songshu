"""Tests for the 榛果API gateway provider profile.

The gateway is special because one ``ProviderProfile`` fronts two wire
protocols (``anthropic_messages`` for claude-*, ``codex_responses`` for
gpt-*). The profile itself stays declarative — the per-model dispatch
lives in ``songshu_cli.models.zhenguoapi_model_api_mode`` — but a handful
of metadata fields need to stay pinned so plugin discovery, picker
fallback, and env-var auto-pickup all keep working.
"""

from __future__ import annotations

import pytest


@pytest.fixture
def zhenguoapi_profile():
    """Resolve the registered 榛果API profile via the public registry."""
    import model_tools  # noqa: F401 — triggers plugin discovery
    import providers

    profile = providers.get_provider_profile("zhenguoapi")
    assert profile is not None, "zhenguoapi provider profile must be registered"
    return profile


class TestZhenGuoAPIProfile:
    def test_identity(self, zhenguoapi_profile):
        assert zhenguoapi_profile.name == "zhenguoapi"
        assert zhenguoapi_profile.aliases == ()
        assert zhenguoapi_profile.display_name == "榛果API"

    def test_env_var_and_base_url(self, zhenguoapi_profile):
        assert zhenguoapi_profile.env_vars == ("ZHENGUO_API_KEY",)
        assert zhenguoapi_profile.base_url == "https://api.zhenguo.ai"

    def test_fallback_models(self, zhenguoapi_profile):
        """Static picker fallback covers both gateway transports."""
        assert zhenguoapi_profile.fallback_models == (
            "claude-opus-4-8",
            "claude-fable-5",
            "gpt-5.6-sol",
            "gpt-5.5",
        )

    def test_fetch_models_is_noop(self, zhenguoapi_profile):
        """The gateway is not guaranteed to expose /v1/models; do not probe.

        Returning ``None`` makes the picker fall back to the static
        ``_PROVIDER_MODELS["zhenguoapi"]`` list, and keeps doctor from
        emitting a spurious 404 against a non-existent catalog endpoint.
        """
        assert zhenguoapi_profile.fetch_models(api_key="dummy") is None
        assert zhenguoapi_profile.fetch_models(api_key=None) is None

    def test_health_check_disabled(self, zhenguoapi_profile):
        """Doctor must skip the /models probe — see fetch_models rationale."""
        assert zhenguoapi_profile.supports_health_check is False

    def test_listed_in_curated_provider_models(self):
        """The CLI picker reads from ``_PROVIDER_MODELS``; the entry must exist."""
        from songshu_cli.models import _PROVIDER_MODELS

        assert "zhenguoapi" in _PROVIDER_MODELS
        models = _PROVIDER_MODELS["zhenguoapi"]
        assert models == [
            "claude-opus-4-8",
            "claude-fable-5",
            "gpt-5.6-sol",
            "gpt-5.5",
        ]
