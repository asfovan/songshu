"""Tests for the retained command registry surfaces."""

from songshu_cli.commands import (
    COMMAND_REGISTRY,
    CommandDef,
    gateway_help_lines,
    resolve_command,
    telegram_bot_commands,
    telegram_menu_commands,
)


def test_registry_is_nonempty_and_typed():
    assert len(COMMAND_REGISTRY) > 30
    assert all(isinstance(entry, CommandDef) for entry in COMMAND_REGISTRY)


def test_resolve_command_handles_aliases():
    cmd = resolve_command("/help")

    assert cmd is not None
    assert cmd.name == "help"


def test_gateway_help_lines_include_core_commands():
    lines = gateway_help_lines()

    assert any("/help" in line for line in lines)
    assert any("/model" in line for line in lines)


def test_telegram_commands_are_clamped_and_unique():
    bot_commands = telegram_bot_commands()
    menu_commands = telegram_menu_commands()

    names = [name for name, _desc in bot_commands]
    assert names
    assert len(names) == len(set(names))
    assert all(len(name) <= 32 for name in names)
    assert len(menu_commands) <= len(bot_commands)
