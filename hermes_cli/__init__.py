"""Backward-compat alias: hermes_cli is now zhenguo_cli."""

import sys
import warnings

import zhenguo_cli as _zhenguo_cli

warnings.warn(
    "`hermes_cli` has been renamed to `zhenguo_cli`. "
    "Update your imports; this alias will be removed in a future release.",
    DeprecationWarning,
    stacklevel=2,
)

sys.modules[__name__] = _zhenguo_cli
