"""Focused tests for retained send_message targets."""

import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from gateway.config import Platform
from tools.send_message_tool import _parse_target_ref, send_message_tool


def _run_async_immediately(coro):
    return asyncio.run(coro)


def test_parse_telegram_topic_target():
    chat_id, thread_id, is_explicit = _parse_target_ref("telegram", "-1001:17585")

    assert chat_id == "-1001"
    assert thread_id == "17585"
    assert is_explicit is True


def test_parse_email_target_keeps_address():
    chat_id, thread_id, is_explicit = _parse_target_ref("email", "ops@example.com")

    assert chat_id is None
    assert thread_id is None
    assert is_explicit is False


def test_unknown_platform_returns_error():
    result = json.loads(
        send_message_tool(
            {"action": "send", "target": "removed-platform:123", "message": "hello"}
        )
    )

    assert "Unknown platform" in result["error"]


def test_send_message_routes_retained_telegram_target():
    config = SimpleNamespace(
        platforms={Platform.TELEGRAM: SimpleNamespace(enabled=True, token="***", extra={})},
        get_home_channel=lambda _platform: None,
    )

    with patch("gateway.config.load_gateway_config", return_value=config), \
         patch("tools.interrupt.is_interrupted", return_value=False), \
         patch("model_tools._run_async", side_effect=_run_async_immediately), \
         patch("tools.send_message_tool._send_to_platform", new=AsyncMock(return_value={"success": True})) as send_mock, \
         patch("gateway.mirror.mirror_to_session", return_value=True):
        result = json.loads(
            send_message_tool(
                {"action": "send", "target": "telegram:-1001", "message": "hello"}
            )
        )

    assert result["success"] is True
    send_mock.assert_awaited_once()
    assert send_mock.await_args.args[:4] == (
        Platform.TELEGRAM,
        config.platforms[Platform.TELEGRAM],
        "-1001",
        "hello",
    )
