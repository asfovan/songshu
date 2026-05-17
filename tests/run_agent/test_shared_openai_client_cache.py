"""Z5.1 shared OpenAI client cache: hit, miss, dead-eviction, LRU."""

from unittest.mock import patch

import pytest

import run_agent
from run_agent import (
    AIAgent,
    _get_shared_openai_client_cache_stats,
    _reset_shared_openai_client_cache_for_tests,
)


@pytest.fixture(autouse=True)
def _reset_cache():
    _reset_shared_openai_client_cache_for_tests()
    yield
    _reset_shared_openai_client_cache_for_tests()


def _make_agent(provider="custom", api_key="key-A", base_url="https://api.example.com/v1"):
    return AIAgent(
        api_key=api_key,
        base_url=base_url,
        provider=provider,
        model="test/model",
        quiet_mode=True,
        skip_context_files=True,
        skip_memory=True,
    )


def _fake_openai_factory(constructed):
    class _FakeOpenAI:
        def __init__(self, **kwargs):
            self._kwargs = kwargs
            self._http_client = kwargs.get("http_client")
            self._closed = False
            constructed.append(self)

        def close(self):
            self._closed = True
            if self._http_client is not None:
                try:
                    self._http_client.close()
                except Exception:
                    pass

    return _FakeOpenAI


def test_cache_returns_same_client_for_identical_credentials():
    constructed: list = []
    agent = _make_agent()
    with patch("run_agent.OpenAI", _fake_openai_factory(constructed)):
        _reset_shared_openai_client_cache_for_tests()
        c1 = agent._create_openai_client(
            {"api_key": "key-A", "base_url": "https://api.example.com/v1"},
            reason="t1",
            shared=True,
        )
        c2 = agent._create_openai_client(
            {"api_key": "key-A", "base_url": "https://api.example.com/v1"},
            reason="t2",
            shared=True,
        )
    assert c1 is c2
    assert len(constructed) == 1
    stats = _get_shared_openai_client_cache_stats()
    assert stats["hits"] == 1
    assert stats["misses"] == 1
    assert stats["size"] == 1


def test_cache_keyed_per_api_key():
    constructed: list = []
    agent = _make_agent()
    with patch("run_agent.OpenAI", _fake_openai_factory(constructed)):
        _reset_shared_openai_client_cache_for_tests()
        a = agent._create_openai_client(
            {"api_key": "key-A", "base_url": "https://api.example.com/v1"},
            reason="a",
            shared=True,
        )
        b = agent._create_openai_client(
            {"api_key": "key-B", "base_url": "https://api.example.com/v1"},
            reason="b",
            shared=True,
        )
    assert a is not b
    assert len(constructed) == 2
    assert _get_shared_openai_client_cache_stats()["size"] == 2


def test_cache_keyed_per_base_url():
    constructed: list = []
    agent = _make_agent()
    with patch("run_agent.OpenAI", _fake_openai_factory(constructed)):
        _reset_shared_openai_client_cache_for_tests()
        a = agent._create_openai_client(
            {"api_key": "k", "base_url": "https://one.example.com/v1"},
            reason="a",
            shared=True,
        )
        b = agent._create_openai_client(
            {"api_key": "k", "base_url": "https://two.example.com/v1"},
            reason="b",
            shared=True,
        )
    assert a is not b


def test_cache_evicts_dead_client_on_hit_and_rebuilds():
    constructed: list = []
    agent = _make_agent()
    with patch("run_agent.OpenAI", _fake_openai_factory(constructed)):
        _reset_shared_openai_client_cache_for_tests()
        first = agent._create_openai_client(
            {"api_key": "k", "base_url": "https://api.example.com/v1"},
            reason="initial",
            shared=True,
        )
        first.close()
        second = agent._create_openai_client(
            {"api_key": "k", "base_url": "https://api.example.com/v1"},
            reason="rebuild",
            shared=True,
        )
    assert second is not first
    assert len(constructed) == 2
    stats = _get_shared_openai_client_cache_stats()
    assert stats["evictions"] >= 1


def test_close_skipped_for_cached_client():
    constructed: list = []
    agent = _make_agent()
    with patch("run_agent.OpenAI", _fake_openai_factory(constructed)):
        _reset_shared_openai_client_cache_for_tests()
        c = agent._create_openai_client(
            {"api_key": "k", "base_url": "https://api.example.com/v1"},
            reason="t",
            shared=True,
        )
        agent._close_openai_client(c, reason="agent_close", shared=True)
    # Cached client must not be closed by the canonical close path
    assert getattr(c, "_closed", False) is False


def test_non_shared_clients_are_not_cached():
    constructed: list = []
    agent = _make_agent()
    with patch("run_agent.OpenAI", _fake_openai_factory(constructed)):
        _reset_shared_openai_client_cache_for_tests()
        a = agent._create_openai_client(
            {"api_key": "k", "base_url": "https://api.example.com/v1"},
            reason="req1",
            shared=False,
        )
        b = agent._create_openai_client(
            {"api_key": "k", "base_url": "https://api.example.com/v1"},
            reason="req2",
            shared=False,
        )
    assert a is not b
    assert len(constructed) == 2
    assert _get_shared_openai_client_cache_stats()["size"] == 0


def test_cache_lru_bound_drops_oldest():
    constructed: list = []
    agent = _make_agent()
    with patch("run_agent.OpenAI", _fake_openai_factory(constructed)):
        _reset_shared_openai_client_cache_for_tests()
        for i in range(run_agent._SHARED_OPENAI_CLIENT_CACHE_MAX + 3):
            agent._create_openai_client(
                {"api_key": f"k-{i}", "base_url": "https://api.example.com/v1"},
                reason=f"i{i}",
                shared=True,
            )
    stats = _get_shared_openai_client_cache_stats()
    assert stats["size"] == run_agent._SHARED_OPENAI_CLIENT_CACHE_MAX
    assert stats["evictions"] >= 3
