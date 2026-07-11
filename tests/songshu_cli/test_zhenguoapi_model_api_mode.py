"""Tests for `zhenguoapi_model_api_mode` per-model api_mode dispatch.

The 榛果API gateway (https://api.zhenguo.ai) multiplexes two wire protocols
behind one base URL + one API key. The dispatcher decides which protocol a
given model uses purely from the model-name prefix, so the rule needs to be
pinned: a regression that routes ``gpt-5.5`` to ``/v1/messages`` (or
``claude-fable-5`` to ``/v1/responses``) would silently 404 every call.
"""

from songshu_cli.models import zhenguoapi_model_api_mode
from songshu_cli.runtime_provider import (
    _resolve_explicit_runtime,
    _resolve_runtime_from_pool_entry,
)
from agent.credential_pool import PooledCredential


class TestZhenGuoAPIModelApiMode:
    """Model-name → api_mode mapping for the 榛果API gateway."""

    def test_claude_models_use_anthropic_messages(self):
        assert zhenguoapi_model_api_mode("claude-fable-5") == "anthropic_messages"
        assert zhenguoapi_model_api_mode("claude-sonnet-4-6") == "anthropic_messages"
        assert zhenguoapi_model_api_mode("claude-haiku-4-5-20251001") == "anthropic_messages"

    def test_gpt_models_use_codex_responses(self):
        assert zhenguoapi_model_api_mode("gpt-5.6-sol") == "codex_responses"
        assert zhenguoapi_model_api_mode("gpt-5.5") == "codex_responses"
        assert zhenguoapi_model_api_mode("gpt-5.4") == "codex_responses"
        assert zhenguoapi_model_api_mode("gpt-4o") == "codex_responses"

    def test_case_insensitive(self):
        assert zhenguoapi_model_api_mode("CLAUDE-FABLE-5") == "anthropic_messages"
        assert zhenguoapi_model_api_mode("GPT-5.5") == "codex_responses"

    def test_empty_returns_none(self):
        assert zhenguoapi_model_api_mode("") is None
        assert zhenguoapi_model_api_mode(None) is None
        assert zhenguoapi_model_api_mode("   ") is None

    def test_unknown_model_returns_none(self):
        """Unknown families fall back to caller's default (chat_completions)."""
        assert zhenguoapi_model_api_mode("llama-3.1-70b") is None
        assert zhenguoapi_model_api_mode("deepseek-v4-pro") is None
        assert zhenguoapi_model_api_mode("o1-preview") is None

    def test_runtime_dispatch_uses_renamed_provider_id(self):
        entry = PooledCredential.from_dict(
            "zhenguoapi",
            {
                "access_token": "test-key",
                "base_url": "https://api.zhenguo.ai",
            },
        )

        claude_runtime = _resolve_runtime_from_pool_entry(
            provider="zhenguoapi",
            entry=entry,
            requested_provider="zhenguoapi",
            model_cfg={},
            target_model="claude-fable-5",
        )
        gpt_runtime = _resolve_runtime_from_pool_entry(
            provider="zhenguoapi",
            entry=entry,
            requested_provider="zhenguoapi",
            model_cfg={},
            target_model="gpt-5.6-sol",
        )

        assert claude_runtime["api_mode"] == "anthropic_messages"
        assert gpt_runtime["api_mode"] == "codex_responses"

    def test_explicit_runtime_keeps_model_specific_transport(self):
        """In-session /model switches pass explicit credentials back in."""
        common = {
            "provider": "zhenguoapi",
            "requested_provider": "zhenguoapi",
            "model_cfg": {},
            "explicit_api_key": "test-key",
            "explicit_base_url": "https://api.zhenguo.ai",
        }

        claude_runtime = _resolve_explicit_runtime(
            **common,
            target_model="claude-fable-5",
        )
        gpt_runtime = _resolve_explicit_runtime(
            **common,
            target_model="gpt-5.6-sol",
        )

        assert claude_runtime is not None
        assert gpt_runtime is not None
        assert claude_runtime["api_mode"] == "anthropic_messages"
        assert gpt_runtime["api_mode"] == "codex_responses"
