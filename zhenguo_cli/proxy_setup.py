"""HTTP/HTTPS proxy management for Songshu's messaging gateway.

The gateway daemon (under systemd) does not inherit the calling shell's
environment, so a user whose shell exports HTTPS_PROXY but never persists
it to ~/.songshu/.env will see Telegram/Discord/etc. fail with timeouts
once the gateway becomes a service. This module gives setup wizards a
small toolkit for detecting that situation and persisting the right keys.

Public surface:
  - detect_shell_proxy()      — pre-dotenv shell snapshot, uppercase-folded
  - get_persisted_proxy()     — values currently saved in .env
  - persist_proxy(...)        — write the HTTPS/HTTP/NO_PROXY triple to .env
  - clear_proxy()             — remove all three from .env
  - shell_has_proxy_to_persist() — auto-detect trigger condition
  - prompt_proxy_menu()       — full enable/change/disable menu
  - maybe_autodetect_prompt() — default-yes prompt when shell has a proxy
                                 and .env doesn't (idempotent, safe to call
                                 from multiple wizard entry points)
"""
from __future__ import annotations

from zhenguo_cli._initial_env import SHELL_ENV
from zhenguo_cli.config import (
    get_env_value,
    remove_env_value,
    save_env_value,
)

PROXY_KEYS = ("HTTPS_PROXY", "HTTP_PROXY", "NO_PROXY")

# Sensible default for NO_PROXY: loopback + RFC1918 private ranges, so
# local services (songshu dashboard on 127.0.0.1:9119, LAN APIs) bypass
# the proxy and don't get routed through a Telegram-bound tunnel.
DEFAULT_NO_PROXY = (
    "192.168.*,172.31.*,172.30.*,172.29.*,172.28.*,172.27.*,172.26.*,"
    "172.25.*,172.24.*,172.23.*,172.22.*,172.21.*,172.20.*,172.19.*,"
    "172.18.*,172.17.*,172.16.*,10.*,127.*,localhost"
)


def detect_shell_proxy() -> dict[str, str]:
    """Return HTTPS_PROXY/HTTP_PROXY/NO_PROXY values the user had set in
    their shell at process exec time. Lowercase variants are folded into
    the uppercase keys. Empty values are filtered out.
    """
    result: dict[str, str] = {}
    for key in PROXY_KEYS:
        for variant in (key, key.lower()):
            val = SHELL_ENV.get(variant)
            if val and val.strip():
                result.setdefault(key, val.strip())
                break
    return result


def get_persisted_proxy() -> dict[str, str]:
    """Return proxy values currently saved in ~/.songshu/.env (only non-empty)."""
    result: dict[str, str] = {}
    for key in PROXY_KEYS:
        val = get_env_value(key)
        if val and val.strip():
            result[key] = val.strip()
    return result


def persist_proxy(
    https: str, http: str | None = None, no_proxy: str | None = None
) -> None:
    """Write the proxy triple to .env. Defaults:
      - http_proxy   defaults to the https_proxy URL (single-tunnel setups)
      - no_proxy     defaults to DEFAULT_NO_PROXY (loopback + RFC1918)
    """
    https = https.strip()
    save_env_value("HTTPS_PROXY", https)
    save_env_value("HTTP_PROXY", (http or https).strip())
    save_env_value("NO_PROXY", (no_proxy or DEFAULT_NO_PROXY).strip())


def clear_proxy() -> None:
    """Remove all three proxy keys from .env (silent if absent)."""
    for key in PROXY_KEYS:
        remove_env_value(key)


def shell_has_proxy_to_persist() -> bool:
    """Auto-detect trigger: shell has a proxy and .env doesn't."""
    return bool(detect_shell_proxy()) and not get_persisted_proxy()


# ─── Interactive prompts ────────────────────────────────────────────────
# These are split out from setup.py so both `songshu setup network` and
# `songshu gateway setup` can reuse the same UX without circular imports.


def maybe_autodetect_prompt() -> bool:
    """Default-yes prompt fired when shell has a proxy and .env doesn't.

    No-op (returns False) when there's nothing to persist or when .env
    already carries a proxy — safe to call from multiple entry points
    without risk of nagging the user repeatedly.

    Returns True if the user accepted and the proxy was written.
    """
    if not shell_has_proxy_to_persist():
        return False

    # Lazy import — keeps proxy_setup importable without curses/tty deps
    # in places like test harnesses that touch detect_shell_proxy().
    from zhenguo_cli.setup import prompt_yes_no, print_info, print_success

    shell = detect_shell_proxy()
    https = shell.get("HTTPS_PROXY") or shell.get("HTTP_PROXY", "")
    if not https:
        return False

    print()
    print_info(f"Detected proxy in your shell: HTTPS_PROXY={https}")
    print_info(
        "Without persisting this to .env, the gateway daemon (under systemd)"
    )
    print_info(
        "can't reach api.telegram.org / Discord / Feishu — it doesn't inherit"
    )
    print_info("the env you're typing into right now.")

    if not prompt_yes_no("Save this proxy to .env so the daemon uses it?", True):
        print_info("Skipped — set later with `songshu setup network`.")
        return False

    persist_proxy(
        https=https,
        http=shell.get("HTTP_PROXY"),
        no_proxy=shell.get("NO_PROXY"),
    )
    print_success("Proxy saved to ~/.songshu/.env")
    return True


def prompt_proxy_menu() -> None:
    """Full enable/change/disable menu for `songshu setup network`."""
    from zhenguo_cli.setup import (
        prompt_choice,
        prompt,
        print_info,
        print_success,
    )

    persisted = get_persisted_proxy()
    shell = detect_shell_proxy()

    print()
    if persisted:
        print_info("Currently persisted in ~/.songshu/.env:")
        for key in PROXY_KEYS:
            if key in persisted:
                print_info(f"  {key}={persisted[key]}")
    else:
        print_info("No proxy is currently saved in ~/.songshu/.env.")

    if shell:
        shell_proxy = shell.get("HTTPS_PROXY") or shell.get("HTTP_PROXY")
        persisted_proxy = persisted.get("HTTPS_PROXY") or persisted.get("HTTP_PROXY")
        if shell_proxy and shell_proxy != persisted_proxy:
            print_info(
                f"Your shell exports HTTPS_PROXY={shell_proxy} "
                "(not yet saved)."
            )

    # Build choices based on current state. Each label is self-describing
    # — the user shouldn't need to scan back to the print_info block above
    # to know what choosing "Keep" actually keeps. Long URLs get truncated
    # so a stray auth-in-URL proxy doesn't blow past the terminal width.
    def _shorten(url: str, limit: int = 50) -> str:
        if len(url) <= limit:
            return url
        return url[: limit - 1] + "…"

    choices: list[str] = []
    actions: list[str] = []  # parallel list of action codes

    if shell and not persisted:
        shell_https = shell.get("HTTPS_PROXY", "")
        choices.append(f"Enable — use shell value ({_shorten(shell_https)})")
        actions.append("enable_shell")

    if persisted:
        persisted_https = persisted.get("HTTPS_PROXY") or persisted.get("HTTP_PROXY") or ""
        keep_label = (
            f"Keep current — HTTPS_PROXY={_shorten(persisted_https)}"
            if persisted_https
            else "Keep current settings"
        )
        choices.append(keep_label)
        actions.append("keep")
        choices.append("Change proxy URL")
        actions.append("change")
        choices.append("Disable — clear proxy from .env")
        actions.append("disable")
    else:
        choices.append("Enter a proxy URL manually")
        actions.append("change")
        choices.append("Keep current — no proxy")
        actions.append("keep")

    idx = prompt_choice("What would you like to do?", choices, 0)
    action = actions[idx]

    if action == "keep":
        print_info("No changes.")
        return

    if action == "disable":
        clear_proxy()
        print_success("Proxy removed from .env.")
        return

    if action == "enable_shell":
        persist_proxy(
            https=shell.get("HTTPS_PROXY", ""),
            http=shell.get("HTTP_PROXY"),
            no_proxy=shell.get("NO_PROXY"),
        )
        print_success("Shell proxy saved to .env.")
        return

    # action == "change"
    default_url = (
        persisted.get("HTTPS_PROXY")
        or shell.get("HTTPS_PROXY")
        or ""
    )
    url = prompt(
        "Proxy URL (http://, https://, socks5://)",
        default=default_url,
    ).strip()
    if not url:
        print_info("Empty input — no changes.")
        return
    persist_proxy(https=url)
    print_success(f"Proxy saved: HTTPS_PROXY={url}")
