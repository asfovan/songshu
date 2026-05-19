"""ZhenGuo API (榛果) provider profile.

Unified gateway at ``https://api.zhenguo.ai`` that multiplexes two wire
protocols under one base URL + one API key:

  - ``claude-*`` models  → POST /v1/messages  (anthropic_messages transport,
                                               x-api-key + anthropic-version)
  - ``gpt-*`` models     → POST /v1/responses (codex_responses transport,
                                               Bearer auth, OpenAI Responses
                                               canonical body shape)

The per-model api_mode dispatch lives in
``zhenguo_cli.models.zhenguo_api_model_api_mode`` and is invoked by
``zhenguo_cli.runtime_provider._resolve_runtime_from_pool_entry`` —
same pattern as Azure Foundry / Copilot / OpenCode.

``fetch_models`` is intentionally a no-op: the gateway is not guaranteed
to expose ``/v1/models``, so the picker falls back to the static
``_PROVIDER_MODELS["zhenguo-api"]`` entry.
"""

from providers import register_provider
from providers.base import ProviderProfile


class ZhenguoApiProfile(ProviderProfile):
    """ZhenGuo gateway — Claude + GPT under one key."""

    def fetch_models(
        self,
        *,
        api_key: str | None = None,
        timeout: float = 8.0,
    ) -> list[str] | None:
        return None


zhenguo_api = ZhenguoApiProfile(
    name="zhenguo-api",
    aliases=("zhenguo", "榛果"),
    api_mode="chat_completions",  # placeholder; real dispatch is per-model
    env_vars=("ZHENGUO_AGENT_API_KEY",),
    display_name="ZhenGuo API (榛果)",
    description="ZhenGuo unified gateway — Claude + GPT under one key",
    signup_url="https://api.zhenguo.ai",
    base_url="https://api.zhenguo.ai",
    fallback_models=(
        "claude-opus-4-7",
        "gpt-5.5",
    ),
    default_aux_model="",
    supports_health_check=False,
)

register_provider(zhenguo_api)
