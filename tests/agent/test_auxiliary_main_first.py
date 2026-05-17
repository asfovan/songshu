"""Regression tests for the ``auto`` -> main-model-first policy."""

from __future__ import annotations

from unittest.mock import MagicMock, patch


class TestResolveAutoMainFirst:
    """_resolve_auto() must prefer the configured main provider and model."""

    def test_deepseek_main_uses_main_model_for_aux(self, monkeypatch):
        monkeypatch.setenv("DEEPSEEK_API_KEY", "ds-test")

        with patch(
            "agent.auxiliary_client._read_main_provider", return_value="deepseek",
        ), patch(
            "agent.auxiliary_client._read_main_model", return_value="deepseek-chat",
        ), patch(
            "agent.auxiliary_client.resolve_provider_client"
        ) as mock_resolve:
            mock_client = MagicMock()
            mock_resolve.return_value = (mock_client, "deepseek-chat")

            from agent.auxiliary_client import _resolve_auto

            client, model = _resolve_auto()

        assert client is mock_client
        assert model == "deepseek-chat"
        mock_resolve.assert_called_once()
        assert mock_resolve.call_args.args[0] == "deepseek"
        assert mock_resolve.call_args.args[1] == "deepseek-chat"

    def test_main_unavailable_falls_through_to_retained_chain(self):
        chain_client = MagicMock()
        with patch(
            "agent.auxiliary_client._read_main_provider", return_value="anthropic",
        ), patch(
            "agent.auxiliary_client._read_main_model", return_value="claude-opus",
        ), patch(
            "agent.auxiliary_client.resolve_provider_client",
            return_value=(None, None),
        ), patch(
            "agent.auxiliary_client._try_custom_endpoint",
            return_value=(chain_client, "local-model"),
        ):
            from agent.auxiliary_client import _resolve_auto

            client, model = _resolve_auto()

        assert client is chain_client
        assert model == "local-model"

    def test_no_main_config_uses_chain_directly(self):
        chain_client = MagicMock()
        with patch(
            "agent.auxiliary_client._read_main_provider", return_value="",
        ), patch(
            "agent.auxiliary_client._read_main_model", return_value="",
        ), patch(
            "agent.auxiliary_client._try_custom_endpoint",
            return_value=(chain_client, "local-model"),
        ):
            from agent.auxiliary_client import _resolve_auto

            client, model = _resolve_auto()

        assert client is chain_client
        assert model == "local-model"

    def test_runtime_override_wins_over_config(self):
        with patch(
            "agent.auxiliary_client._read_main_provider",
            return_value="deepseek",
        ), patch(
            "agent.auxiliary_client._read_main_model", return_value="config-model",
        ), patch(
            "agent.auxiliary_client.resolve_provider_client"
        ) as mock_resolve:
            mock_resolve.return_value = (MagicMock(), "runtime-model")

            from agent.auxiliary_client import _resolve_auto

            _resolve_auto(main_runtime={
                "provider": "anthropic",
                "model": "runtime-model",
                "base_url": "",
                "api_key": "",
                "api_mode": "",
            })

        assert mock_resolve.call_args.args[0] == "anthropic"
        assert mock_resolve.call_args.args[1] == "runtime-model"


class TestResolveVisionMainFirst:
    """Vision auto-detection prefers retained main providers first."""

    def test_anthropic_main_vision_uses_main_model(self):
        with patch(
            "agent.auxiliary_client._read_main_provider", return_value="anthropic",
        ), patch(
            "agent.auxiliary_client._read_main_model",
            return_value="claude-sonnet-4.6",
        ), patch(
            "agent.auxiliary_client.resolve_provider_client"
        ) as mock_resolve, patch(
            "agent.auxiliary_client._resolve_task_provider_model",
            return_value=("auto", None, None, None, None),
        ):
            mock_client = MagicMock()
            mock_resolve.return_value = (mock_client, "claude-sonnet-4.6")

            from agent.auxiliary_client import resolve_vision_provider_client

            provider, client, model = resolve_vision_provider_client()

        assert provider == "anthropic"
        assert client is mock_client
        assert model == "claude-sonnet-4.6"
        assert mock_resolve.call_args.args[0] == "anthropic"
        assert mock_resolve.call_args.args[1] == "claude-sonnet-4.6"
        assert mock_resolve.call_args.kwargs.get("is_vision") is True

    def test_zai_vision_override_preserved(self):
        with patch(
            "agent.auxiliary_client._read_main_provider", return_value="zai",
        ), patch(
            "agent.auxiliary_client._read_main_model",
            return_value="glm-5.1",
        ), patch(
            "agent.auxiliary_client.resolve_provider_client"
        ) as mock_resolve, patch(
            "agent.auxiliary_client._resolve_task_provider_model",
            return_value=("auto", None, None, None, None),
        ):
            mock_resolve.return_value = (MagicMock(), "glm-5v-turbo")

            from agent.auxiliary_client import resolve_vision_provider_client

            provider, client, model = resolve_vision_provider_client()

        assert provider == "zai"
        assert client is not None
        assert mock_resolve.call_args.args[1] == "glm-5v-turbo"
        assert mock_resolve.call_args.kwargs.get("is_vision") is True

    def test_main_unavailable_vision_falls_through_to_retained_backends(self):
        fallback_client = MagicMock()
        with patch(
            "agent.auxiliary_client._read_main_provider", return_value="deepseek",
        ), patch(
            "agent.auxiliary_client._read_main_model", return_value="deepseek-chat",
        ), patch(
            "agent.auxiliary_client.resolve_provider_client",
            return_value=(None, None),
        ), patch(
            "agent.auxiliary_client._resolve_strict_vision_backend",
            return_value=(fallback_client, "claude-haiku-4-5-20251001"),
        ), patch(
            "agent.auxiliary_client._resolve_task_provider_model",
            return_value=("auto", None, None, None, None),
        ):
            from agent.auxiliary_client import resolve_vision_provider_client

            provider, client, model = resolve_vision_provider_client()

        assert provider == "anthropic"
        assert client is fallback_client
        assert model == "claude-haiku-4-5-20251001"

    def test_explicit_provider_override_still_wins(self):
        with patch(
            "agent.auxiliary_client._read_main_provider", return_value="deepseek",
        ), patch(
            "agent.auxiliary_client._read_main_model",
            return_value="deepseek-chat",
        ), patch(
            "agent.auxiliary_client._resolve_task_provider_model",
            return_value=("anthropic", None, None, None, None),
        ), patch(
            "agent.auxiliary_client._resolve_strict_vision_backend"
        ) as mock_strict:
            mock_strict.return_value = (MagicMock(), "claude-haiku-4-5-20251001")

            from agent.auxiliary_client import resolve_vision_provider_client

            provider, client, model = resolve_vision_provider_client()

        assert provider == "anthropic"
        assert client is not None
        assert model == "claude-haiku-4-5-20251001"
        mock_strict.assert_called_once_with("anthropic", None)


def test_aggregator_providers_constant_removed():
    import agent.auxiliary_client as aux_mod

    assert not hasattr(aux_mod, "_AGGREGATOR_PROVIDERS")
