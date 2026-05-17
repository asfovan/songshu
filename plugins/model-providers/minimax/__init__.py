"""MiniMax China provider profile."""

from providers import register_provider
from providers.base import ProviderProfile

minimax_cn = ProviderProfile(
    name="minimax-cn",
    aliases=("minimax", "mini-max", "minimax-china", "minimax_cn"),
    api_mode="anthropic_messages",
    env_vars=("MINIMAX_CN_API_KEY", "MINIMAX_API_KEY"),
    base_url="https://api.minimax.chat/anthropic",
    auth_type="api_key",
    default_aux_model="MiniMax-M2.7",
)

register_provider(minimax_cn)
