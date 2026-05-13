"""doctor.py — comprehensive setup checker for wikictl.

Powers ``wikictl doctor``. Reports everything wikictl can detect about
the user's environment so they can debug "is this set up correctly?"
without grepping multiple files.

Checks:
    1. Python version + wikictl version + install path
    2. Vault discovery (WIKI_DIR env, vault found, page counts)
    3. MCP server smoke-test (can we import and build the server?)
    4. Obsidian CLI presence + app status
    5. Detected AI-tool integrations in the current cwd
    6. Common-issue hints
"""

from __future__ import annotations

import os
import platform
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class CheckResult:
    """One named check in the doctor report."""

    name: str
    status: str             # "ok" | "warn" | "fail" | "info"
    summary: str
    detail: list[str] = field(default_factory=list)


@dataclass
class DoctorReport:
    checks: list[CheckResult] = field(default_factory=list)

    def add(self, *args: Any, **kwargs: Any) -> None:
        self.checks.append(CheckResult(*args, **kwargs))

    @property
    def has_failures(self) -> bool:
        return any(c.status == "fail" for c in self.checks)

    @property
    def has_warnings(self) -> bool:
        return any(c.status == "warn" for c in self.checks)


# ---------------------------------------------------------------------------
# Individual checks
# ---------------------------------------------------------------------------

def _check_python(report: DoctorReport) -> None:
    v = sys.version_info
    label = f"{v.major}.{v.minor}.{v.micro}"
    if (v.major, v.minor) >= (3, 11):
        report.add(
            "Python version", "ok",
            f"Python {label} on {platform.system()} {platform.machine()}",
            detail=[sys.executable],
        )
    else:
        report.add(
            "Python version", "fail",
            f"Python {label} is too old",
            detail=["wikictl requires Python 3.11 or newer."],
        )


def _check_wikictl(report: DoctorReport) -> None:
    try:
        from importlib.metadata import version, PackageNotFoundError
        try:
            v = version("wikictl")
        except PackageNotFoundError:
            v = "(editable / not installed via pip)"
    except Exception:  # noqa: BLE001
        v = "(unknown)"

    import wikictl
    report.add(
        "wikictl install", "ok",
        f"version={v}",
        detail=[f"package: {Path(wikictl.__file__).resolve().parent}"],
    )


def _check_vault(report: DoctorReport, wiki_root: Path | None) -> None:
    from wikictl.wiki import Wiki, WikiNotFoundError, find_wiki_root

    env = os.environ.get("WIKI_DIR")
    detail: list[str] = []
    if env:
        detail.append(f"WIKI_DIR={env}")
    else:
        detail.append("WIKI_DIR not set (will walk up from cwd)")

    try:
        root = wiki_root if wiki_root is not None else find_wiki_root(Path.cwd())
    except WikiNotFoundError as exc:
        report.add(
            "Vault", "warn",
            "No vault found",
            detail=detail + [str(exc),
                             "Run `wikictl init <path>` to create one."],
        )
        return

    try:
        wiki = Wiki(root)
        info = wiki.status()
    except Exception as exc:  # noqa: BLE001
        report.add(
            "Vault", "fail",
            f"Could not load vault at {root}",
            detail=detail + [str(exc)],
        )
        return

    pages_total = sum(info.page_counts.values())
    pages_breakdown = ", ".join(
        f"{t}={n}" for t, n in sorted(info.page_counts.items())
    ) or "(empty)"
    report.add(
        "Vault", "ok",
        f"{root}",
        detail=detail + [
            f"pages: {pages_total} ({pages_breakdown})",
            f"sources: {info.source_count}, "
            f"raw ingested {info.raw_ingested}/{info.raw_total}",
            f"orphans: {info.orphan_count}, "
            f"contradictions: {info.contradiction_count}, "
            f"stale: {info.stale_count}",
        ],
    )


def _check_mcp(report: DoctorReport) -> None:
    try:
        from wikictl.mcp_server import build_server
        server = build_server()
        # FastMCP doesn't expose tools cleanly without async iteration —
        # but successful build means the server is registered correctly.
        report.add(
            "MCP server", "ok",
            "Builds cleanly; ready to spawn via `wikictl serve-mcp`",
            detail=[f"server name: {server.name}"],
        )
    except Exception as exc:  # noqa: BLE001
        report.add(
            "MCP server", "fail",
            f"build_server() failed: {exc}",
        )


def _check_obsidian(report: DoctorReport, wiki_root: Path | None) -> None:
    from wikictl import obsidian

    if wiki_root is None:
        wiki_root = Path.cwd()

    cli = obsidian.cli_available()
    app = obsidian.app_running() if cli else False

    if cli and app:
        status = "ok"
        summary = "Obsidian CLI + app both available"
    elif cli and not app:
        status = "info"
        summary = "Obsidian CLI on PATH; app not running"
    else:
        status = "info"
        summary = "Obsidian CLI not on PATH (optional)"

    detail: list[str] = []
    if cli:
        import shutil
        detail.append(f"cli: {shutil.which('obsidian')}")
    detail.append(f"app running: {'yes' if app else 'no'}")
    if cli or wiki_root.exists():
        try:
            uri = obsidian.open_uri(obsidian.vault_name(wiki_root))
            detail.append(f"sample URI: {uri}")
        except Exception:  # noqa: BLE001
            pass
    if not cli:
        detail.append(
            "To enable: Obsidian → Settings → General → "
            "'Command line interface'."
        )

    report.add("Obsidian", status, summary, detail=detail)


# Files we expect to find in projects that have wired up specific tools.
_INTEGRATION_PROBES: list[tuple[str, list[str]]] = [
    ("Cursor", [".cursor/rules/wiki-brain.mdc"]),
    ("GitHub Copilot (VS Code)", [".github/copilot-instructions.md",
                                  ".vscode/tasks.json"]),
    ("Antigravity", [".antigravity/wiki-brain.md"]),
    ("Claude Code (CLAUDE.md)", ["CLAUDE.md"]),
]


def _check_integrations(report: DoctorReport, target: Path) -> None:
    detected: list[str] = []
    missing: list[str] = []
    for name, files in _INTEGRATION_PROBES:
        present = [f for f in files if (target / f).exists()]
        if present:
            detected.append(f"{name} ({', '.join(present)})")
        else:
            missing.append(name)

    if detected:
        report.add(
            "AI-tool integrations", "ok",
            f"{len(detected)} detected in {target}",
            detail=detected + (
                [f"not found: {', '.join(missing)}"] if missing else []
            ),
        )
    else:
        report.add(
            "AI-tool integrations", "info",
            f"None detected in {target}",
            detail=[
                "Run `wikictl install-integration <tool>` to wire one up.",
                "Or: `wikictl install-integration list` to see all.",
            ],
        )


# ---------------------------------------------------------------------------
# Public entry points
# ---------------------------------------------------------------------------

def run_doctor(
    wiki_root: Path | None = None,
    *,
    target: Path | None = None,
) -> DoctorReport:
    """Run all checks and return a structured report.

    ``wiki_root`` overrides vault discovery (otherwise honours WIKI_DIR /
    cwd walk-up). ``target`` is the directory to probe for tool
    integrations (defaults to cwd).
    """
    report = DoctorReport()
    _check_python(report)
    _check_wikictl(report)
    _check_vault(report, wiki_root)
    _check_mcp(report)
    _check_obsidian(report, wiki_root)
    _check_integrations(report, target or Path.cwd())
    return report


def report_to_dict(report: DoctorReport) -> dict[str, Any]:
    """Serialise a report for JSON / MCP output."""
    return {
        "checks": [asdict(c) for c in report.checks],
        "has_failures": report.has_failures,
        "has_warnings": report.has_warnings,
    }
