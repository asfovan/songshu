"""Tests for `zhenguo_api_model_api_mode` per-model api_mode dispatch.

The Songshu gateway (https://api.zhenguo.ai) multiplexes two wire protocols
behind one base URL + one API key.  The dispatcher decides which protocol a
given model uses purely from the model-name prefix, so the rule needs to be
pinned: a regression that routes ``gpt-5.5`` to ``/v1/messages`` (or
``claude-opus-4-7`` to ``/v1/responses``) would silently 404 every call.
"""

from zhenguo_cli.models import zhenguo_api_model_api_mode


class TestZhenguoApiModelApiMode:
    """Model-name → api_mode mapping for the Songshu gateway."""

    def test_claude_models_use_anthropic_messages(self):
        assert zhenguo_api_model_api_mode("claude-opus-4-7") == "anthropic_messages"
        assert zhenguo_api_model_api_mode("claude-sonnet-4-6") == "anthropic_messages"
        assert zhenguo_api_model_api_mode("claude-haiku-4-5-20251001") == "anthropic_messages"

    def test_gpt_models_use_codex_responses(self):
        assert zhenguo_api_model_api_mode("gpt-5.5") == "codex_responses"
        assert zhenguo_api_model_api_mode("gpt-5.4") == "codex_responses"
        assert zhenguo_api_model_api_mode("gpt-4o") == "codex_responses"

    def test_case_insensitive(self):
        assert zhenguo_api_model_api_mode("CLAUDE-OPUS-4-7") == "anthropic_messages"
        assert zhenguo_api_model_api_mode("GPT-5.5") == "codex_responses"

    def test_empty_returns_none(self):
        assert zhenguo_api_model_api_mode("") is None
        assert zhenguo_api_model_api_mode(None) is None
        assert zhenguo_api_model_api_mode("   ") is None

    def test_unknown_model_returns_none(self):
        """Unknown families fall back to caller's default (chat_completions)."""
        assert zhenguo_api_model_api_mode("llama-3.1-70b") is None
        assert zhenguo_api_model_api_mode("deepseek-v4-pro") is None
        assert zhenguo_api_model_api_mode("o1-preview") is None
