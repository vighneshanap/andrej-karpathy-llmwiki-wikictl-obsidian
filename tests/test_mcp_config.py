"""Tests for the mcp_config snippet builder."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from wikictl.mcp_config import (
    build_snippet,
    build_with_metadata,
    list_clients,
    list_patterns,
)


def test_list_clients_includes_expected() -> None:
    clients = list_clients()
    assert "claude-code" in clients
    assert "cursor" in clients
    assert "antigravity" in clients


def test_list_patterns_includes_three() -> None:
    patterns = list_patterns()
    assert "per-project" in patterns
    # At least one of centralized / centralised should be exposed.
    assert any(p in patterns for p in ("centralised", "centralized"))
    assert "hybrid" in patterns


def test_per_project_snippet_omits_wiki_dir(tmp_path: Path) -> None:
    snippet = build_snippet("cursor", "per-project", tmp_path)
    parsed = json.loads(snippet)
    server = parsed["mcpServers"]["wiki-project"]
    args = " ".join(server["args"])
    assert "--wiki-dir" not in args
    assert "serve-mcp" in args


def test_centralised_snippet_includes_wiki_dir(tmp_path: Path) -> None:
    snippet = build_snippet("cursor", "centralised", tmp_path / "brain")
    parsed = json.loads(snippet)
    server = parsed["mcpServers"]["wiki"]
    args = " ".join(server["args"])
    assert "--wiki-dir" in args
    assert "brain" in args


def test_hybrid_snippet_uses_tool_prefix(tmp_path: Path) -> None:
    snippet = build_snippet("cursor", "hybrid", tmp_path / "brain")
    parsed = json.loads(snippet)
    servers = parsed["mcpServers"]
    assert "wiki" in servers
    assert "wiki-project" in servers
    project_args = " ".join(servers["wiki-project"]["args"])
    assert "--tool-prefix" in project_args
    assert "project_" in project_args
    # Brain server has --wiki-dir but no tool-prefix.
    brain_args = " ".join(servers["wiki"]["args"])
    assert "--wiki-dir" in brain_args
    assert "--tool-prefix" not in brain_args


def test_unknown_client_raises(tmp_path: Path) -> None:
    with pytest.raises(KeyError):
        build_snippet("nonsense-tool", "per-project", tmp_path)


def test_unknown_pattern_raises(tmp_path: Path) -> None:
    with pytest.raises(KeyError):
        build_snippet("cursor", "magical", tmp_path)


def test_build_with_metadata_returns_full_dict(tmp_path: Path) -> None:
    out = build_with_metadata("cursor", "centralised", tmp_path / "brain")
    assert out["client"] == "cursor"
    assert out["client_title"] == "Cursor"
    assert "config_hint" in out
    assert "snippet" in out
    # The snippet itself should be valid JSON.
    json.loads(out["snippet"])


def test_centralized_alias_works(tmp_path: Path) -> None:
    """Both 'centralized' and 'centralised' should produce identical output."""
    a = build_snippet("cursor", "centralized", tmp_path / "brain")
    b = build_snippet("cursor", "centralised", tmp_path / "brain")
    assert a == b
