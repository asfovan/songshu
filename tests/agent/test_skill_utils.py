"""Tests for agent/skill_utils.py — skill metadata and visibility handling."""

from agent.skill_utils import (
    extract_skill_conditions,
    get_enabled_skill_names,
    resolve_skill_visibility,
)


def test_metadata_as_dict_with_hermes():
    """Normal case: metadata is a dict containing hermes keys."""
    frontmatter = {
        "metadata": {
            "hermes": {
                "fallback_for_toolsets": ["toolset_a"],
                "requires_toolsets": ["toolset_b"],
                "fallback_for_tools": ["tool_x"],
                "requires_tools": ["tool_y"],
            }
        }
    }
    result = extract_skill_conditions(frontmatter)
    assert result["fallback_for_toolsets"] == ["toolset_a"]
    assert result["requires_toolsets"] == ["toolset_b"]
    assert result["fallback_for_tools"] == ["tool_x"]
    assert result["requires_tools"] == ["tool_y"]


def test_metadata_as_string_does_not_crash():
    """Bug case: metadata is a non-dict truthy value (e.g. a YAML string)."""
    frontmatter = {"metadata": "some text"}
    result = extract_skill_conditions(frontmatter)
    assert result == {
        "fallback_for_toolsets": [],
        "requires_toolsets": [],
        "fallback_for_tools": [],
        "requires_tools": [],
    }


def test_metadata_as_none():
    """metadata key is present but set to null/None."""
    frontmatter = {"metadata": None}
    result = extract_skill_conditions(frontmatter)
    assert result == {
        "fallback_for_toolsets": [],
        "requires_toolsets": [],
        "fallback_for_tools": [],
        "requires_tools": [],
    }


def test_metadata_missing_entirely():
    """metadata key is absent from frontmatter."""
    frontmatter = {"name": "my-skill", "description": "Does stuff."}
    result = extract_skill_conditions(frontmatter)
    assert result == {
        "fallback_for_toolsets": [],
        "requires_toolsets": [],
        "fallback_for_tools": [],
        "requires_tools": [],
    }


def test_get_enabled_skill_names_reads_global_config(tmp_path, monkeypatch):
    config = tmp_path / "config.yaml"
    config.write_text(
        "skills:\n"
        "  enabled:\n"
        "    - skill-a\n"
        "    - skill-b\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("SONGSHU_HOME", str(tmp_path))
    monkeypatch.setenv("SONGSHU_HOME", str(tmp_path))
    monkeypatch.delenv("HERMES_PLATFORM", raising=False)
    monkeypatch.delenv("HERMES_SESSION_PLATFORM", raising=False)

    assert get_enabled_skill_names() == {"skill-a", "skill-b"}


def test_get_enabled_skill_names_platform_override(tmp_path, monkeypatch):
    config = tmp_path / "config.yaml"
    config.write_text(
        "skills:\n"
        "  enabled:\n"
        "    - global-skill\n"
        "  platform_enabled:\n"
        "    telegram:\n"
        "      - telegram-skill\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("SONGSHU_HOME", str(tmp_path))
    monkeypatch.setenv("SONGSHU_HOME", str(tmp_path))

    assert get_enabled_skill_names(platform="telegram") == {"telegram-skill"}


def test_resolve_skill_visibility_always_on_wins():
    assert resolve_skill_visibility(
        "songshu-agent",
        None,
        enabled_set=set(),
        disabled_set={"songshu-agent"},
    )


def test_resolve_skill_visibility_disabled_overrides_enabled():
    assert not resolve_skill_visibility(
        "demo",
        None,
        enabled_set={"demo"},
        disabled_set={"demo"},
    )


def test_resolve_skill_visibility_default_hidden():
    assert not resolve_skill_visibility(
        "demo",
        None,
        enabled_set=set(),
        disabled_set=set(),
    )


def test_resolve_skill_visibility_accepts_directory_name_alias():
    assert resolve_skill_visibility(
        "frontmatter-name",
        "directory-name",
        enabled_set={"directory-name"},
        disabled_set=set(),
    )
