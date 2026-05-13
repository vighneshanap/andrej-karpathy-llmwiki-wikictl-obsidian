"""install.py -copy integration files into a project.

Powers ``wikictl install-integration <tool>`` -copies the right rules,
instructions, and config files for each AI tool (cursor, copilot,
antigravity, claude-code) into the user's project so they don't have to
clone the wikictl repo to wire up the integration.
"""

from __future__ import annotations

import importlib.resources as pkg_resources
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class IntegrationFile:
    """A single file an integration installs into the user's project."""

    source: str          # path within wikictl/integrations/<tool>/
    dest: str            # path relative to project root where it goes
    description: str     # one-line summary for the user


@dataclass
class Integration:
    name: str
    title: str
    files: list[IntegrationFile] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Integration registry
# ---------------------------------------------------------------------------

INTEGRATIONS: dict[str, Integration] = {
    "cursor": Integration(
        name="cursor",
        title="Cursor -MCP rules file",
        files=[
            IntegrationFile(
                source="cursor/wiki-brain.mdc",
                dest=".cursor/rules/wiki-brain.mdc",
                description="Single-vault rules (per-project or centralised brain)",
            ),
        ],
        notes=[
            "After install, configure the wikictl MCP server in Cursor "
            "Settings → MCP. See docs/setup-cursor.md.",
            "For the hybrid (two-vault) pattern, use --hybrid: it installs "
            "wiki-brain-hybrid.mdc instead of wiki-brain.mdc.",
        ],
    ),
    "cursor-hybrid": Integration(
        name="cursor-hybrid",
        title="Cursor -hybrid two-vault rules",
        files=[
            IntegrationFile(
                source="cursor/wiki-brain-hybrid.mdc",
                dest=".cursor/rules/wiki-brain.mdc",
                description="Hybrid rules: brain + project wiki, distinct tool namespaces",
            ),
        ],
        notes=[
            "Configure two MCP servers in Cursor: 'wiki' (brain) and "
            "'wiki-project' (with --tool-prefix project_).",
            "See docs/setup-cursor.md for the JSON config block.",
        ],
    ),
    "copilot": Integration(
        name="copilot",
        title="GitHub Copilot + VS Code",
        files=[
            IntegrationFile(
                source="vscode-copilot/copilot-instructions.md",
                dest=".github/copilot-instructions.md",
                description="Tells Copilot how the wiki works and what JSON to produce",
            ),
            IntegrationFile(
                source="vscode-copilot/tasks.json",
                dest=".vscode/tasks.json",
                description="VS Code tasks for capture, search, lint (one-keystroke workflow)",
            ),
        ],
        notes=[
            "Edit .github/copilot-instructions.md -fill in the PROJECT "
            "SPECIFICS section for your stack and wiki path.",
            "Bind Ctrl+Shift+Alt+W to the 'Wiki: Capture session' task. "
            "See docs/setup-copilot.md.",
        ],
    ),
    "antigravity": Integration(
        name="antigravity",
        title="Antigravity -agent instructions",
        files=[
            IntegrationFile(
                source="antigravity/instructions.md",
                dest=".antigravity/wiki-brain.md",
                description="Agent system-prompt content for wiki maintenance",
            ),
        ],
        notes=[
            "Paste the contents of .antigravity/wiki-brain.md into your "
            "Antigravity agent's custom-instructions / system-prompt field.",
            "If your version supports MCP, also add the wikictl MCP server. "
            "See docs/setup-antigravity.md.",
        ],
    ),
    "claude-code": Integration(
        name="claude-code",
        title="Claude Code - slash commands (/wiki-ingest, /wiki-ask, ...)",
        files=[
            IntegrationFile(
                source="claude-code/commands/wiki-ingest.md",
                dest=".claude/commands/wiki-ingest.md",
                description="/wiki-ingest <raw-file> - full ingest workflow",
            ),
            IntegrationFile(
                source="claude-code/commands/wiki-ask.md",
                dest=".claude/commands/wiki-ask.md",
                description="/wiki-ask <question> - search + answer with citations",
            ),
            IntegrationFile(
                source="claude-code/commands/wiki-status.md",
                dest=".claude/commands/wiki-status.md",
                description="/wiki-status - vault health summary",
            ),
            IntegrationFile(
                source="claude-code/commands/wiki-lint.md",
                dest=".claude/commands/wiki-lint.md",
                description="/wiki-lint - walk through lint issues",
            ),
            IntegrationFile(
                source="claude-code/commands/wiki-capture.md",
                dest=".claude/commands/wiki-capture.md",
                description="/wiki-capture - persist this session as wiki pages",
            ),
            IntegrationFile(
                source="claude-code/commands/wiki-affected.md",
                dest=".claude/commands/wiki-affected.md",
                description="/wiki-affected <raw-file> - recon before ingest",
            ),
            IntegrationFile(
                source="claude-code/commands/wiki-open.md",
                dest=".claude/commands/wiki-open.md",
                description="/wiki-open [page] - open in Obsidian",
            ),
            IntegrationFile(
                source="claude-code/commands/wiki-graph.md",
                dest=".claude/commands/wiki-graph.md",
                description="/wiki-graph <page> - link neighborhood",
            ),
        ],
        notes=[
            "Claude Code picks up new slash commands automatically - no restart needed.",
            "These install at the project level (.claude/commands/). For global "
            "access in every Claude Code session, pass --target ~ to install at "
            "~/.claude/commands/ instead.",
            "Also add the wikictl MCP server to ~/.claude/settings.json - "
            "see docs/setup-claude-code.md. The slash commands assume the "
            "MCP server is configured.",
            "The natural-language path still works ('ingest raw/foo.md', etc.) - "
            "slash commands are a shortcut, not a replacement.",
        ],
    ),
}


# ---------------------------------------------------------------------------
# Installation
# ---------------------------------------------------------------------------

def list_integrations() -> dict[str, Integration]:
    return INTEGRATIONS


def get_integration(name: str) -> Integration:
    if name not in INTEGRATIONS:
        raise KeyError(
            f"Unknown integration '{name}'. "
            f"Available: {', '.join(sorted(INTEGRATIONS))}"
        )
    return INTEGRATIONS[name]


def install_integration(
    name: str,
    target: Path,
    *,
    overwrite: bool = False,
) -> dict[str, Any]:
    """Install a named integration into ``target`` (the user's project root).

    Returns a dict with ``installed``, ``skipped``, and ``errors`` lists.
    """
    integration = get_integration(name)
    target = target.resolve()
    target.mkdir(parents=True, exist_ok=True)

    sources_root = _integrations_root()

    installed: list[str] = []
    skipped: list[str] = []
    errors: list[str] = []

    for f in integration.files:
        src = sources_root / f.source
        dst = target / f.dest

        if not src.exists():
            errors.append(f"source missing: {f.source}")
            continue

        if dst.exists() and not overwrite:
            skipped.append(str(dst.relative_to(target)) + "  (already exists, use --overwrite)")
            continue

        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        installed.append(str(dst.relative_to(target)))

    return {
        "integration": integration,
        "installed": installed,
        "skipped": skipped,
        "errors": errors,
    }


def _integrations_root() -> Path:
    """Locate the integrations/ directory.

    Three layouts to support:
    - Wheel install: packaged inside ``wikictl/integrations/`` via
      hatchling force-include.
    - Editable install (pip install -e .): present at the repo root.
    - Source checkout running tests: also at repo root.
    """
    # Try the packaged location first.
    try:
        packaged = pkg_resources.files("wikictl").joinpath("integrations")
        # ``files()`` returns a Traversable; use it as a Path-like.
        packaged_path = Path(str(packaged))
        if packaged_path.is_dir():
            return packaged_path
    except (ModuleNotFoundError, FileNotFoundError, AttributeError):
        pass

    # Fall back to the repo root (editable installs, dev checkouts).
    pkg_root = Path(__file__).resolve().parent.parent.parent
    candidate = pkg_root / "integrations"
    if candidate.is_dir():
        return candidate

    raise RuntimeError(
        "Could not locate integrations/ directory. "
        "Reinstall wikictl, or clone the repo and run from there."
    )
