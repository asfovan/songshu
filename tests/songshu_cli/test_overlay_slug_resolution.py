"""Test retained overlay provider slug resolution after Phase Z3 pruning."""

import os
from unittest.mock import patch

from songshu_cli.model_switch import list_authenticated_providers


# -- kimi-for-coding alias in auth.py ----------------------------------------

def test_kimi_for_coding_alias():
    """resolve_provider('kimi-for-coding') should return 'kimi-coding'."""
    from songshu_cli.auth import resolve_provider

    result = resolve_provider("kimi-for-coding")
    assert result == "kimi-coding"


# -- Retained slug mismatch provider -----------------------------------------

@patch.dict(os.environ, {"KIMI_API_KEY": "fake-key"}, clear=False)
def test_kimi_for_coding_overlay_uses_hermes_slug():
    """kimi-for-coding overlay should resolve to slug='kimi-coding'."""
    providers = list_authenticated_providers(current_provider="kimi-coding")

    kimi = next((p for p in providers if p["slug"] == "kimi-coding"), None)
    assert kimi is not None, "kimi-coding should appear when KIMI_API_KEY is set"
    assert kimi["is_current"] is True

    # Must NOT appear under the models.dev key
    kimi_mdev = next((p for p in providers if p["slug"] == "kimi-for-coding"), None)
    assert kimi_mdev is None, "kimi-for-coding slug should not appear (resolved to kimi-coding)"

