"""Tests for the Phase Z3 retained API-key providers."""

from __future__ import annotations

import pytest

from songshu_cli.auth import (
    PROVIDER_REGISTRY,
    AuthError,
    get_api_key_provider_status,
    resolve_api_key_provider_credentials,
    resolve_provider,
)


PROVIDER_ENV_VARS = (
    "OPENAI_API_KEY",
    "ANTHROPIC_API_KEY",
    "ANTHROPIC_TOKEN",
    "CLAUDE_CODE_OAUTH_TOKEN",
    "GLM_API_KEY",
    "ZAI_API_KEY",
    "Z_AI_API_KEY",
    "KIMI_API_KEY",
    "KIMI_CN_API_KEY",
    "KIMI_CODING_API_KEY",
    "MINIMAX_API_KEY",
    "MINIMAX_CN_API_KEY",
    "DEEPSEEK_API_KEY",
    "OPENAI_BASE_URL",
    "ANTHROPIC_BASE_URL",
    "GLM_BASE_URL",
    "KIMI_BASE_URL",
    "MINIMAX_CN_BASE_URL",
    "DEEPSEEK_BASE_URL",
)


@pytest.fixture(autouse=True)
def _clear_provider_env(monkeypatch):
    for key in PROVIDER_ENV_VARS:
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setattr("songshu_cli.auth._load_auth_store", lambda: {})


def test_provider_registry_is_pruned_to_retained_auth_providers():
    # Auto-extension at auth.py:203-235 injects plugin-discovered api_key
    # providers AND their aliases into PROVIDER_REGISTRY so resolve_provider()
    # accepts both forms — hence ``蜂鸟`` / ``fengniao-api`` alongside ``fengniao``.
    assert set(PROVIDER_REGISTRY) == {
        "openai-codex",
        "zai",
        "kimi-coding",
        "anthropic",
        "minimax-cn",
        "deepseek",
        "fengniao",
        "蜂鸟",
        "fengniao-api",
    }


@pytest.mark.parametrize(
    ("provider_id", "name", "auth_type", "base_url"),
    [
        ("openai-codex", "OpenAI Codex", "oauth_external", "https://chatgpt.com/backend-api/codex"),
        ("zai", "Z.AI / GLM", "api_key", "https://api.z.ai/api/paas/v4"),
        ("kimi-coding", "Kimi / Moonshot (China)", "api_key", "https://api.moonshot.cn/v1"),
        ("anthropic", "Anthropic", "api_key", "https://api.anthropic.com"),
        ("minimax-cn", "MiniMax (China)", "api_key", "https://api.minimaxi.com/anthropic"),
        ("deepseek", "DeepSeek", "api_key", "https://api.deepseek.com/v1"),
    ],
)
def test_retained_provider_profiles(provider_id, name, auth_type, base_url):
    profile = PROVIDER_REGISTRY[provider_id]
    assert profile.name == name
    assert profile.auth_type == auth_type
    assert profile.inference_base_url == base_url


def test_kimi_env_vars_are_cn_direct():
    profile = PROVIDER_REGISTRY["kimi-coding"]
    assert profile.api_key_env_vars == ("KIMI_API_KEY", "KIMI_CN_API_KEY", "KIMI_CODING_API_KEY")
    assert profile.base_url_env_var == "KIMI_BASE_URL"


def test_minimax_alias_resolves_to_cn_provider():
    assert resolve_provider("minimax") == "minimax-cn"
    assert resolve_provider("minimax_cn") == "minimax-cn"


def test_removed_provider_is_unknown():
    with pytest.raises(AuthError):
        resolve_provider("openrouter")


def test_auto_detects_deepseek_key(monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "sk-ds")
    assert resolve_provider("auto") == "deepseek"


def test_resolve_kimi_credentials(monkeypatch):
    monkeypatch.setenv("KIMI_API_KEY", "sk-kimi-cn")
    creds = resolve_api_key_provider_credentials("kimi-coding")
    assert creds["provider"] == "kimi-coding"
    assert creds["api_key"] == "sk-kimi-cn"
    assert creds["base_url"] == "https://api.moonshot.cn/v1"


def test_resolve_minimax_cn_credentials(monkeypatch):
    monkeypatch.setenv("MINIMAX_CN_API_KEY", "sk-mm")
    creds = resolve_api_key_provider_credentials("minimax-cn")
    assert creds["provider"] == "minimax-cn"
    assert creds["api_key"] == "sk-mm"
    assert creds["base_url"] == "https://api.minimaxi.com/anthropic"


def test_provider_status_for_unconfigured_removed_provider_is_empty():
    status = get_api_key_provider_status("openrouter")
    assert status == {"configured": False}
