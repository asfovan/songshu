"""Resolve ZHENGUO_HOME for standalone skill scripts.

Skill scripts may run outside the zhenguo process (e.g. system Python,
nix env, CI) where ``zhenguo_constants`` is not importable.  This module
provides the same ``get_zhenguo_home()`` and ``display_zhenguo_home()``
contracts as ``zhenguo_constants`` without requiring it on ``sys.path``.

When ``zhenguo_constants`` IS available it is used directly so that any
future enhancements (profile resolution, Docker detection, etc.) are
picked up automatically.  The fallback path replicates the core logic
from ``zhenguo_constants.py`` using only the stdlib.

All scripts under ``google-workspace/scripts/`` should import from here
instead of duplicating the ``ZHENGUO_HOME = Path(os.getenv(...))`` pattern.
"""

from __future__ import annotations

import os
from pathlib import Path

try:
    from zhenguo_constants import display_zhenguo_home as display_zhenguo_home
    from zhenguo_constants import get_zhenguo_home as get_zhenguo_home
except (ModuleNotFoundError, ImportError):

    def get_zhenguo_home() -> Path:
        """Return the zhenguo home directory (default: ~/.zhenguo).

        Mirrors ``zhenguo_constants.get_zhenguo_home()``."""
        val = os.environ.get("ZHENGUO_HOME", "").strip()
        return Path(val) if val else Path.home() / ".zhenguo"

    def display_zhenguo_home() -> str:
        """Return a user-friendly ``~/``-shortened display string.

        Mirrors ``zhenguo_constants.display_zhenguo_home()``."""
        home = get_zhenguo_home()
        try:
            return "~/" + str(home.relative_to(Path.home()))
        except ValueError:
            return str(home)
