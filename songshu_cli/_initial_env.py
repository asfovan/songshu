"""Snapshot of os.environ as it was when this process exec'd.

Captured at module-import time so callers can distinguish env vars the
user set in their shell from values dotenv loaded out of ~/.songshu/.env
(see env_loader.load_hermes_dotenv, which calls dotenv with
override=True — after that runs, os.environ no longer tells you which
source a key came from).

This module MUST be imported before env_loader.load_hermes_dotenv runs.
songshu_cli.main does that explicitly; other entry points that need the
distinction should follow the same ordering.
"""
from __future__ import annotations

import os

SHELL_ENV: dict[str, str] = dict(os.environ)
