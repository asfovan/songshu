"""
Skills configuration for ZhenGuo.
`zhenguo skills` enters this module.

Toggle individual skills or categories on/off, globally or per-platform.
Config stored in ~/.zhenguo/config.yaml under:

  skills:
    enabled: [skill-a, skill-b]           # global opt-in allow-list
    platform_enabled:                     # per-platform allow-list override
      telegram: [skill-c]
    platform_disabled:                    # per-platform deny override
      telegram: [skill-d]
      cli: []
"""
from typing import List, Optional, Set

from zhenguo_cli.config import cfg_get, load_config, save_config
from zhenguo_cli.colors import Colors, color
from zhenguo_cli.platforms import PLATFORMS as _PLATFORMS

# Backward-compatible view: {key: label_string} so existing code that
# iterates ``PLATFORMS.items()`` or calls ``PLATFORMS.get(key)`` keeps
# working without changes to every call site.
PLATFORMS = {k: info.label for k, info in _PLATFORMS.items() if k != "api_server"}

# ─── Config Helpers ───────────────────────────────────────────────────────────

def get_disabled_skills(config: dict, platform: Optional[str] = None) -> Set[str]:
    """Return disabled skill names. Platform-specific list falls back to global."""
    skills_cfg = config.get("skills", {})
    global_disabled = set(skills_cfg.get("disabled", []))
    if platform is None:
        return global_disabled
    platform_disabled = cfg_get(skills_cfg, "platform_disabled", platform)
    if platform_disabled is None:
        return global_disabled
    return set(platform_disabled)


def get_enabled_skills(config: dict, platform: Optional[str] = None) -> Set[str]:
    """Return opt-in enabled skill names. Platform-specific list overrides global."""
    skills_cfg = config.get("skills", {})
    global_enabled = set(skills_cfg.get("enabled", []))
    if platform is None:
        return global_enabled
    platform_enabled = cfg_get(skills_cfg, "platform_enabled", platform)
    if platform_enabled is None:
        return global_enabled
    return set(platform_enabled)


def save_enabled_skills(config: dict, enabled: Set[str], platform: Optional[str] = None):
    """Persist enabled skill names to config."""
    config.setdefault("skills", {})
    if platform is None:
        config["skills"]["enabled"] = sorted(enabled)
    else:
        config["skills"].setdefault("platform_enabled", {})
        config["skills"]["platform_enabled"][platform] = sorted(enabled)
    save_config(config)


def save_disabled_skills(config: dict, disabled: Set[str], platform: Optional[str] = None):
    """Persist disabled skill names to config."""
    config.setdefault("skills", {})
    if platform is None:
        config["skills"]["disabled"] = sorted(disabled)
    else:
        config["skills"].setdefault("platform_disabled", {})
        config["skills"]["platform_disabled"][platform] = sorted(disabled)
    save_config(config)


# ─── Skill Discovery ─────────────────────────────────────────────────────────

def _list_all_skills() -> List[dict]:
    """Return all installed skills (ignoring disabled state)."""
    try:
        from tools.skills_tool import _find_all_skills
        return _find_all_skills(include_not_enabled=True)
    except Exception:
        return []


def _get_categories(skills: List[dict]) -> List[str]:
    """Return sorted unique category names (None -> 'uncategorized')."""
    return sorted({s["category"] or "uncategorized" for s in skills})


# ─── Platform Selection ──────────────────────────────────────────────────────

def _select_platform() -> Optional[str]:
    """Ask user which platform to configure, or global."""
    options = [("global", "All platforms (global default)")] + list(PLATFORMS.items())
    print()
    print(color("  Configure skills for:", Colors.BOLD))
    for i, (key, label) in enumerate(options, 1):
        print(f"  {i}. {label}")
    print()
    try:
        raw = input(color("  Select [1]: ", Colors.YELLOW)).strip()
    except (KeyboardInterrupt, EOFError):
        return None
    if not raw:
        return None  # global
    try:
        idx = int(raw) - 1
        if 0 <= idx < len(options):
            key = options[idx][0]
            return None if key == "global" else key
    except ValueError:
        pass
    return None


# ─── Category Toggle ─────────────────────────────────────────────────────────

def _toggle_by_category(skills: List[dict], enabled: Set[str]) -> Set[str]:
    """Toggle all skills in a category at once."""
    from zhenguo_cli.curses_ui import curses_checklist

    categories = _get_categories(skills)
    cat_labels = []
    # A category is "enabled" (checked) when any skill in it is enabled.
    pre_selected = set()
    for i, cat in enumerate(categories):
        cat_skills = [s["name"] for s in skills if (s["category"] or "uncategorized") == cat]
        cat_labels.append(f"{cat} ({len(cat_skills)} skills)")
        if any(s in enabled for s in cat_skills):
            pre_selected.add(i)

    chosen = curses_checklist(
        "Categories — toggle entire categories",
        cat_labels, pre_selected, cancel_returns=pre_selected,
    )

    new_enabled = set(enabled)
    for i, cat in enumerate(categories):
        cat_skills = {s["name"] for s in skills if (s["category"] or "uncategorized") == cat}
        if i in chosen:
            new_enabled |= cat_skills
        else:
            new_enabled -= cat_skills
    return new_enabled


# ─── Entry Point ──────────────────────────────────────────────────────────────

def skills_command(args=None):
    """Entry point for `zhenguo skills`."""
    from zhenguo_cli.curses_ui import curses_checklist

    config = load_config()
    skills = _list_all_skills()

    if not skills:
        print(color("  No skills installed.", Colors.DIM))
        return

    # Step 1: Select platform
    platform = _select_platform()
    platform_label = PLATFORMS.get(platform, "All platforms") if platform else "All platforms"

    # Step 2: Select mode — individual or by category
    print()
    print(color(f"  Configure for: {platform_label}", Colors.DIM))
    print()
    print("  1. Toggle individual skills")
    print("  2. Toggle by category")
    print()
    try:
        mode = input(color("  Select [1]: ", Colors.YELLOW)).strip() or "1"
    except (KeyboardInterrupt, EOFError):
        return

    enabled = get_enabled_skills(config, platform)

    if mode == "2":
        new_enabled = _toggle_by_category(skills, enabled)
    else:
        # Build labels and map indices → skill names
        labels = [
            f"{s['name']}  ({s['category'] or 'uncategorized'})  —  {s['description'][:55]}"
            for s in skills
        ]
        # "selected" = enabled — matches the [✓] convention
        pre_selected = {i for i, s in enumerate(skills) if s["name"] in enabled}
        chosen = curses_checklist(
            f"Skills for {platform_label}",
            labels, pre_selected, cancel_returns=pre_selected,
        )
        new_enabled = {skills[i]["name"] for i in chosen}

    if new_enabled == enabled:
        print(color("  No changes.", Colors.DIM))
        return

    save_enabled_skills(config, new_enabled, platform)
    not_enabled_count = len(skills) - len(new_enabled)
    print(color(f"✓ Saved: {len(new_enabled)} enabled, {not_enabled_count} not enabled ({platform_label}).", Colors.GREEN))
