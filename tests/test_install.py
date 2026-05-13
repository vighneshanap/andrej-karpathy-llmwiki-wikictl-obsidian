"""Tests for the install registry and the install_integration command."""

from __future__ import annotations

from pathlib import Path

import pytest

from wikictl.install import (
    INTEGRATIONS,
    get_integration,
    install_integration,
    list_integrations,
)


def test_registry_has_expected_integrations() -> None:
    names = set(list_integrations())
    expected = {"cursor", "cursor-hybrid", "copilot", "antigravity", "claude-code"}
    assert expected.issubset(names), f"Missing: {expected - names}"


def test_unknown_integration_raises() -> None:
    with pytest.raises(KeyError):
        get_integration("nonsense")


def test_claude_code_ships_eight_slash_commands() -> None:
    integ = get_integration("claude-code")
    # Eight slash commands from the bundle.
    assert len(integ.files) == 8
    dests = [f.dest for f in integ.files]
    expected_basenames = {
        "wiki-ingest.md", "wiki-ask.md", "wiki-status.md", "wiki-lint.md",
        "wiki-capture.md", "wiki-affected.md", "wiki-open.md", "wiki-graph.md",
    }
    actual = {Path(d).name for d in dests}
    assert actual == expected_basenames
    # All install under .claude/commands/.
    assert all(d.startswith(".claude/commands/") or d.startswith(".claude\\commands\\")
               for d in dests)


def test_install_claude_code_writes_all_commands(tmp_path: Path) -> None:
    result = install_integration("claude-code", tmp_path)
    assert result["errors"] == []
    assert len(result["installed"]) == 8

    # Sanity-check one file's contents — it should have the expected
    # frontmatter description.
    ingest = tmp_path / ".claude" / "commands" / "wiki-ingest.md"
    assert ingest.exists()
    content = ingest.read_text(encoding="utf-8")
    assert "description:" in content
    assert "$ARGUMENTS" in content


def test_install_skips_existing_without_overwrite(tmp_path: Path) -> None:
    install_integration("claude-code", tmp_path)
    second = install_integration("claude-code", tmp_path)
    assert len(second["skipped"]) == 8
    assert second["installed"] == []


def test_install_overwrites_with_flag(tmp_path: Path) -> None:
    install_integration("claude-code", tmp_path)
    second = install_integration("claude-code", tmp_path, overwrite=True)
    assert len(second["installed"]) == 8
    assert second["skipped"] == []


def test_all_registered_source_files_exist() -> None:
    """Every IntegrationFile.source must resolve to a real file in the package."""
    from wikictl.install import _integrations_root
    root = _integrations_root()
    for name, integ in INTEGRATIONS.items():
        for f in integ.files:
            src = root / f.source
            assert src.exists(), f"{name}: missing source file {f.source}"
