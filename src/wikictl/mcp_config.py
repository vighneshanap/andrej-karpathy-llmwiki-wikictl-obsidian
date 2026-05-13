"""mcp_config.py — generate ready-to-paste MCP config snippets.

Saves the user from copying JSON from docs and editing paths by hand.
``wikictl mcp-config <client>`` prints a snippet matching the client's
expected format with paths filled in from the current vault and the
right command for the platform (``wikictl`` on Linux/macOS,
``python -m wikictl`` on Windows).
"""

from __future__ import annotations

import json
import platform
from pathlib import Path
from typing import Any


# Platform-aware command — Windows users hit PATH issues with the wikictl
# .exe shim, so prefer `python -m wikictl` there.
def _command_argv() -> tuple[str, list[str]]:
    if platform.system() == "Windows":
        return "python", ["-m", "wikictl"]
    return "wikictl", []


def _server_args(
    *,
    wiki_dir: str | None,
    tool_prefix: str = "",
) -> list[str]:
    args = ["serve-mcp"]
    if wiki_dir:
        args.extend(["--wiki-dir", wiki_dir])
    if tool_prefix:
        args.extend(["--tool-prefix", tool_prefix])
    return args


def _entry(
    *,
    wiki_dir: str | None = None,
    tool_prefix: str = "",
) -> dict[str, Any]:
    cmd, prefix = _command_argv()
    return {
        "command": cmd,
        "args": prefix + _server_args(wiki_dir=wiki_dir, tool_prefix=tool_prefix),
    }


# ---------------------------------------------------------------------------
# Per-pattern snippet builders
# ---------------------------------------------------------------------------

def _per_project_snippet(_vault: Path) -> dict[str, Any]:
    """Per-project pattern: no --wiki-dir, walks up from cwd."""
    return {
        "mcpServers": {
            "wiki-project": _entry(),
        }
    }


def _centralised_snippet(vault: Path) -> dict[str, Any]:
    """Centralised brain: one server pointed at the vault."""
    return {
        "mcpServers": {
            "wiki": _entry(wiki_dir=str(vault)),
        }
    }


def _hybrid_snippet(vault: Path) -> dict[str, Any]:
    """Hybrid: brain server + project server with --tool-prefix project_."""
    return {
        "mcpServers": {
            "wiki": _entry(wiki_dir=str(vault)),
            "wiki-project": _entry(tool_prefix="project_"),
        }
    }


_PATTERNS = {
    "per-project": _per_project_snippet,
    "centralized": _centralised_snippet,
    "centralised": _centralised_snippet,   # accept either spelling
    "hybrid": _hybrid_snippet,
}


# ---------------------------------------------------------------------------
# Public client list
# ---------------------------------------------------------------------------

CLIENTS: dict[str, dict[str, str]] = {
    "claude-code": {
        "title": "Claude Code",
        "config_hint": "Add to ~/.claude/settings.json (or .claude/settings.json in your project)",
    },
    "claude-desktop": {
        "title": "Claude Desktop",
        "config_hint": (
            "macOS:   ~/Library/Application Support/Claude/claude_desktop_config.json\n"
            "Windows: %APPDATA%\\Claude\\claude_desktop_config.json"
        ),
    },
    "cursor": {
        "title": "Cursor",
        "config_hint": "Cursor → Settings → MCP, or ~/.cursor/mcp.json",
    },
    "antigravity": {
        "title": "Antigravity",
        "config_hint": "Add to your Antigravity MCP / Tools settings (varies by version).",
    },
}


def list_clients() -> dict[str, dict[str, str]]:
    return dict(CLIENTS)


def list_patterns() -> list[str]:
    # Deduplicate (centralized vs centralised) for display.
    seen: set = set()
    out: list[str] = []
    for k, v in _PATTERNS.items():
        marker = id(v)
        if marker in seen:
            continue
        seen.add(marker)
        out.append(k)
    return out


def build_snippet(
    client: str,
    pattern: str,
    vault: Path,
) -> str:
    """Return a JSON snippet for the given client + pattern."""
    if client not in CLIENTS:
        raise KeyError(
            f"Unknown client '{client}'. Available: {', '.join(sorted(CLIENTS))}"
        )
    if pattern not in _PATTERNS:
        raise KeyError(
            f"Unknown pattern '{pattern}'. Available: {', '.join(list_patterns())}"
        )

    snippet = _PATTERNS[pattern](vault)
    return json.dumps(snippet, indent=2)


def build_with_metadata(
    client: str,
    pattern: str,
    vault: Path,
) -> dict[str, Any]:
    """Same as build_snippet but with hint text bundled — used by the MCP tool."""
    return {
        "client": client,
        "client_title": CLIENTS[client]["title"],
        "pattern": pattern,
        "config_hint": CLIENTS[client]["config_hint"],
        "snippet": build_snippet(client, pattern, vault),
        "command": _command_argv()[0],
    }
