"""Profile-path parity tests for retained providers."""

import pytest
from agent.transports.chat_completions import ChatCompletionsTransport
from providers import get_provider_profile


@pytest.fixture
def transport():
    return ChatCompletionsTransport()


def _msgs():
    return [{"role": "user", "content": "hello"}]


def _max_tokens_fn(n):
    return {"max_completion_tokens": n}


class TestKimiProfileParity:
    def test_temperature_omitted(self, transport):
        profile = transport.build_kwargs(
            model="kimi-k2", messages=_msgs(), tools=None,
            provider_profile=get_provider_profile("kimi"),
        )
        assert "temperature" not in profile

    def test_max_tokens(self, transport):
        profile = transport.build_kwargs(
            model="kimi-k2", messages=_msgs(), tools=None,
            provider_profile=get_provider_profile("kimi"),
            max_tokens_param_fn=_max_tokens_fn,
        )
        assert profile["max_completion_tokens"] == 32000

    def test_thinking_enabled(self, transport):
        rc = {"enabled": True, "effort": "high"}
        profile = transport.build_kwargs(
            model="kimi-k2", messages=_msgs(), tools=None,
            provider_profile=get_provider_profile("kimi"),
            reasoning_config=rc,
        )
        assert profile["extra_body"]["thinking"] == {"type": "enabled"}
        assert profile["reasoning_effort"] == "high"

    def test_thinking_disabled(self, transport):
        rc = {"enabled": False}
        profile = transport.build_kwargs(
            model="kimi-k2", messages=_msgs(), tools=None,
            provider_profile=get_provider_profile("kimi"),
            reasoning_config=rc,
        )
        assert profile["extra_body"]["thinking"]["type"] == "disabled"
        assert "reasoning_effort" not in profile

    def test_reasoning_effort_default(self, transport):
        rc = {"enabled": True}
        profile = transport.build_kwargs(
            model="kimi-k2", messages=_msgs(), tools=None,
            provider_profile=get_provider_profile("kimi"),
            reasoning_config=rc,
        )
        assert profile["reasoning_effort"] == "medium"


class TestRequestOverridesParity:
    """request_overrides with extra_body must merge identically on both paths."""

    def test_extra_body_override(self, transport):
        kw = transport.build_kwargs(
            model="gpt-5.4", messages=_msgs(), tools=None,
            request_overrides={"extra_body": {"custom_key": "custom_val"}},
        )
        assert kw["extra_body"]["custom_key"] == "custom_val"

    def test_top_level_override(self, transport):
        kw = transport.build_kwargs(
            model="gpt-5.4", messages=_msgs(), tools=None,
            request_overrides={"top_p": 0.9},
        )
        assert kw["top_p"] == 0.9
