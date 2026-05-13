"""obsidian.py — integration with Obsidian and the official Obsidian CLI.

Obsidian compatibility is mostly free — the vault is plain markdown with
wikilinks and YAML frontmatter, both of which Obsidian reads natively.
This module adds three things on top:

1. **Vault discovery for Obsidian's URI scheme.** Builds
   ``obsidian://open?vault=NAME&file=PATH`` URIs that Obsidian's desktop
   handler will route to the right vault.
2. **Detection of the official Obsidian CLI** (released by Obsidian and
   enabled in Settings → "Command line interface"). When present, we
   prefer it over the URI scheme — it focuses files in the running app
   directly, with cleaner cross-platform behaviour.
3. **A ``status_report`` for the ``wikictl obsidian-status`` command** —
   tells the user what their environment looks like.

Everything here is best-effort and **degrades gracefully**: if Obsidian
isn't installed, isn't running, or the CLI isn't on PATH, callers get
``False`` / ``None`` and silently fall back. wikictl never *requires*
Obsidian.
"""

from __future__ import annotations

import shutil
import subprocess
import urllib.parse
import webbrowser
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


# ---------------------------------------------------------------------------
# Detection
# ---------------------------------------------------------------------------

def cli_available() -> bool:
    """Return True iff the official ``obsidian`` CLI is on PATH."""
    return shutil.which("obsidian") is not None


def app_running(timeout: float = 2.0) -> bool:
    """Best-effort check: is the Obsidian desktop app currently running?

    Probes by running ``obsidian eval code="1"`` with a short timeout. The
    eval command requires the app to be running, so success implies it is.
    Any failure mode (CLI not installed, eval errors, timeout, app closed)
    yields ``False``.
    """
    if not cli_available():
        return False
    try:
        result = subprocess.run(
            ["obsidian", "eval", "code=1"],
            capture_output=True,
            timeout=timeout,
            check=False,
        )
    except (subprocess.TimeoutExpired, OSError):
        return False
    return result.returncode == 0


# ---------------------------------------------------------------------------
# Vault name + URI generation
# ---------------------------------------------------------------------------

def vault_name(wiki_root: Path, override: str | None = None) -> str:
    """Resolve the Obsidian vault name to use for URI generation.

    Precedence:
    1. Explicit ``override`` (e.g. from a CLI flag)
    2. ``[obsidian] vault_name = ...`` in the wiki's config (caller passes
       this in via ``override`` after loading config)
    3. The directory name of the vault root
    """
    if override:
        return override
    return wiki_root.resolve().name


def open_uri(vault: str, file_path: str | None = None) -> str:
    """Build an ``obsidian://open?...`` URI.

    ``file_path`` is the path within the vault (POSIX-style, no leading
    slash). When ``None`` or empty, the URI just opens the vault root.
    """
    params: dict[str, str] = {"vault": vault}
    if file_path:
        params["file"] = file_path
    query = urllib.parse.urlencode(params, quote_via=urllib.parse.quote)
    return f"obsidian://open?{query}"


# ---------------------------------------------------------------------------
# Launching
# ---------------------------------------------------------------------------

@dataclass
class LaunchResult:
    """Outcome of trying to launch Obsidian to focus a page."""

    method: str                # "cli" | "uri" | "noop"
    target: str                # the command/URI used
    launched: bool             # did we actually invoke anything?
    error: str | None = None


def open_in_obsidian(
    wiki_root: Path,
    page_rel_path: str | None = None,
    *,
    vault_override: str | None = None,
    prefer_cli: bool = True,
    dry_run: bool = False,
) -> LaunchResult:
    """Open the vault (or a specific page) in Obsidian.

    Strategy:
    1. If ``prefer_cli`` and the ``obsidian`` CLI is available, run
       ``obsidian read path=<page>`` (or just ``obsidian`` to focus the
       vault). The CLI auto-launches Obsidian on most platforms.
    2. Otherwise, build an ``obsidian://`` URI and launch via
       :func:`webbrowser.open`.

    ``page_rel_path`` is relative to the wiki root (POSIX-style; e.g.
    ``"wiki/concepts/auth.md"``). When ``None``, opens the vault root.

    With ``dry_run=True``, returns the planned action without invoking.
    """
    vault = vault_name(wiki_root, vault_override)

    use_cli = prefer_cli and cli_available()

    if use_cli:
        cmd = ["obsidian"]
        if page_rel_path:
            cmd += ["read", f"path={page_rel_path}"]
        target = " ".join(cmd)
        if dry_run:
            return LaunchResult(method="cli", target=target, launched=False)
        try:
            subprocess.Popen(  # noqa: S603 — trusted argv
                cmd,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return LaunchResult(method="cli", target=target, launched=True)
        except OSError as exc:
            # Fall through to URI scheme on launch failure.
            uri = open_uri(vault, page_rel_path)
            if dry_run:
                return LaunchResult(method="uri", target=uri, launched=False)
            try:
                webbrowser.open(uri)
                return LaunchResult(
                    method="uri",
                    target=uri,
                    launched=True,
                    error=f"CLI launch failed ({exc}); fell back to URI",
                )
            except Exception as inner:  # noqa: BLE001
                return LaunchResult(
                    method="uri",
                    target=uri,
                    launched=False,
                    error=str(inner),
                )

    # URI path
    uri = open_uri(vault, page_rel_path)
    if dry_run:
        return LaunchResult(method="uri", target=uri, launched=False)
    try:
        webbrowser.open(uri)
        return LaunchResult(method="uri", target=uri, launched=True)
    except Exception as exc:  # noqa: BLE001
        return LaunchResult(method="uri", target=uri, launched=False, error=str(exc))


def reveal_in_obsidian(
    wiki_root: Path,
    page_rel_path: str,
    *,
    vault_override: str | None = None,
) -> bool:
    """Focus a freshly-written page in the running Obsidian app.

    Silent no-op when the CLI isn't available or the app isn't running.
    Used by ``wikictl capture --reveal``.

    Returns True iff a focus command was successfully dispatched.
    """
    if not cli_available() or not app_running():
        return False
    try:
        subprocess.run(
            ["obsidian", "read", f"path={page_rel_path}"],
            capture_output=True,
            timeout=3.0,
            check=False,
        )
        return True
    except (subprocess.TimeoutExpired, OSError):
        return False


# ---------------------------------------------------------------------------
# Status report
# ---------------------------------------------------------------------------

@dataclass
class ObsidianStatus:
    cli_available: bool
    cli_path: str | None
    app_running: bool
    vault_name: str
    sample_uri: str
    notes: list[str] = field(default_factory=list)


def status_report(
    wiki_root: Path,
    *,
    vault_override: str | None = None,
) -> ObsidianStatus:
    """Generate the data shown by ``wikictl obsidian-status``."""
    cli = cli_available()
    cli_path = shutil.which("obsidian") if cli else None
    running = app_running() if cli else False
    vault = vault_name(wiki_root, vault_override)
    uri = open_uri(vault)

    notes: list[str] = []
    if not cli:
        notes.append(
            "Obsidian CLI not on PATH. wikictl will use the obsidian:// URI "
            "scheme for `open` commands. To enable the official CLI: open "
            "Obsidian → Settings → General → 'Command line interface'."
        )
    elif not running:
        notes.append(
            "Obsidian CLI is installed but the desktop app isn't running. "
            "`wikictl open` will still work (CLI launches the app), but "
            "`--reveal` on capture will silently no-op."
        )
    else:
        notes.append(
            "Obsidian CLI ready and app is running — full integration "
            "available, including `wikictl capture --reveal`."
        )

    return ObsidianStatus(
        cli_available=cli,
        cli_path=cli_path,
        app_running=running,
        vault_name=vault,
        sample_uri=uri,
        notes=notes,
    )


def status_to_dict(status: ObsidianStatus) -> dict[str, Any]:
    """Serialize an :class:`ObsidianStatus` for JSON / MCP output."""
    return {
        "cli_available": status.cli_available,
        "cli_path": status.cli_path,
        "app_running": status.app_running,
        "vault_name": status.vault_name,
        "sample_uri": status.sample_uri,
        "notes": list(status.notes),
    }
