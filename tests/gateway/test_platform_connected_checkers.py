"""Connection checker coverage for retained gateway platforms."""

from unittest.mock import MagicMock

import pytest

from gateway.config import Platform, _BUILTIN_PLATFORM_VALUES, _PLATFORM_CONNECTED_CHECKERS


def test_all_retained_builtins_have_checker_or_generic_token_path():
    generic_token_values = {Platform.TELEGRAM.value}
    checker_values = {p.value for p in _PLATFORM_CONNECTED_CHECKERS}
    missing = set(_BUILTIN_PLATFORM_VALUES) - generic_token_values - checker_values - {"local"}

    assert not missing


@pytest.mark.parametrize("platform, checker", list(_PLATFORM_CONNECTED_CHECKERS.items()))
def test_checker_handles_minimal_config(platform, checker):
    cfg = MagicMock()
    cfg.extra = {}
    cfg.token = None
    cfg.api_key = None
    cfg.enabled = True

    assert isinstance(checker(cfg), bool)


@pytest.mark.parametrize(
    "platform, extra",
    [
        (Platform.EMAIL, {"address": "ops@example.com"}),
        (Platform.API_SERVER, {}),
        (Platform.WEBHOOK, {}),
        (Platform.FEISHU, {"app_id": "app"}),
        (Platform.WECOM, {"bot_id": "bot"}),
        (Platform.WECOM_CALLBACK, {"corp_id": "corp"}),
    ],
)
def test_checker_returns_true_when_configured(platform, extra):
    cfg = MagicMock()
    cfg.extra = extra
    cfg.token = None
    cfg.api_key = None
    cfg.enabled = True

    assert _PLATFORM_CONNECTED_CHECKERS[platform](cfg) is True
