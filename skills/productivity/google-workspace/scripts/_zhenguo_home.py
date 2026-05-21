"""Resolve SONGSHU_HOME for standalone skill scripts.

Skill scripts may run outside the zhenguo process (e.g. system Python,
nix env, CI) where ``zhenguo_constants`` is not importable.  This module
provides the same ``get_songshu_home()`` and ``display_songshu_home()``
contracts as ``zhenguo_constants`` without requiring it on ``sys.path``.

When ``zhenguo_constants`` IS available it is used directly so that any
future enhancements (profile resolution, Docker detection, etc.) are
picked up automatically.  The fallback path replicates the core logic
from ``zhenguo_constants.py`` using only the stdlib.

All scripts under ``google-workspace/scripts/`` should import from here
instead of duplicating the ``SONGSHU_HOME = Path(os.getenv(...))`` pattern.
"""

from __future__ import annotations

import os
from pathlib import Path

try:
    from zhenguo_constants import display_songshu_home as display_songshu_home
    from zhenguo_constants import get_songshu_home as get_songshu_home
except (ModuleNotFoundError, ImportError):

    def get_songshu_home() -> Path:
        """Return the zhenguo home directory (default: ~/.songshu).

        Mirrors ``zhenguo_constants.get_songshu_home()``."""
        val = os.environ.get("SONGSHU_HOME", "").strip()
        return Path(val) if val else Path.home() / ".songshu"

    def display_songshu_home() -> str:
        """Return a user-friendly ``~/``-shortened display string.

        Mirrors ``zhenguo_constants.display_songshu_home()``."""
        home = get_songshu_home()
        try:
            return "~/" + str(home.relative_to(Path.home()))
        except ValueError:
            return str(home)
