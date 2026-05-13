"""capture.py — structured session-to-wiki capture.

Any AI tool (Cursor, Copilot, Antigravity, …) that can call wikictl
either via the MCP server or the CLI can use this module to persist
what was learned, decided, or discovered during a session directly
into the wiki vault.

Data flow
---------
AI tool session
    → agent produces a CaptureSpec (JSON)
    → wiki_capture MCP tool / `wikictl capture` CLI
    → capture_session() writes pages + log entry
    → wiki vault updated, cache refreshed
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any


# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------

@dataclass
class PageSpec:
    """A single wiki page to create or update during a capture."""

    type: str                               # entity / concept / decision / source / analysis
    title: str
    slug: str
    content: str                            # markdown body (no frontmatter — we add it)
    path: str | None = None                 # if None, auto-derived from type + slug
    tags: list[str] = field(default_factory=list)
    sources: list[str] = field(default_factory=list)
    merge: bool = True                      # if page exists: True = append section, False = overwrite


@dataclass
class CaptureSpec:
    """Everything an AI tool sends us for one session."""

    session_summary: str                    # one-sentence description of the session
    tool: str = "unknown"                   # "cursor" | "copilot" | "claude-code" | …
    pages: list[PageSpec] = field(default_factory=list)
    log_kind: str = "capture"
    log_title: str | None = None            # defaults to session_summary


@dataclass
class CaptureResult:
    pages_written: list[str]
    pages_updated: list[str]
    log_entry: str
    errors: list[str]


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def capture_session(wiki: Any, spec: CaptureSpec) -> CaptureResult:
    """Write wiki pages and a log entry for one AI session.

    ``wiki`` is a :class:`wikictl.wiki.Wiki` instance passed in to avoid
    a circular import at module level.
    """
    written: list[str] = []
    updated: list[str] = []
    errors: list[str] = []
    today = date.today().isoformat()

    for ps in spec.pages:
        try:
            rel_path = _resolve_page_path(wiki, ps)
            abs_path = wiki.wiki_dir / rel_path
            abs_path.parent.mkdir(parents=True, exist_ok=True)

            if abs_path.exists() and ps.merge:
                _append_to_page(abs_path, ps, today)
                updated.append(rel_path)
            else:
                _write_new_page(abs_path, ps, today, spec.tool)
                written.append(rel_path)

            # Refresh the graph cache for this page.
            wiki.graph.update_page(abs_path)
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{ps.slug}: {exc}")

    # Append a log entry.
    log_title = spec.log_title or spec.session_summary
    all_pages = written + updated
    body_lines = [f"- tool: {spec.tool}"]
    if all_pages:
        body_lines.append(f"- pages: {', '.join(all_pages)}")
    if errors:
        body_lines.append(f"- errors: {'; '.join(errors)}")

    log_entry_obj = wiki.log_append(
        spec.log_kind,
        log_title,
        body="\n".join(body_lines),
        pages=all_pages or None,
    )
    wiki._invalidate_search()

    return CaptureResult(
        pages_written=written,
        pages_updated=updated,
        log_entry=f"[{log_entry_obj.timestamp}] {log_entry_obj.kind} | {log_entry_obj.title}",
        errors=errors,
    )


def parse_capture_json(raw: str) -> CaptureSpec:
    """Deserialise a JSON string (or file path) into a CaptureSpec.

    Tolerates a UTF-8 BOM at the start of the input — Windows tooling
    (PowerShell ``Out-File -Encoding utf8``, Notepad, …) commonly emits
    one and most parsers refuse it.
    """
    raw = raw.strip()
    if raw.endswith(".json") and len(raw) < 300:
        # ``utf-8-sig`` strips the BOM transparently if present.
        raw = Path(raw).read_text(encoding="utf-8-sig")

    # Strip a stray BOM from in-memory strings too.
    if raw.startswith("﻿"):
        raw = raw.lstrip("﻿")

    data: dict[str, Any] = json.loads(raw)
    pages = [
        PageSpec(
            type=p["type"],
            title=p["title"],
            slug=p.get("slug", _to_slug(p["title"])),
            content=p.get("content", ""),
            path=p.get("path"),
            tags=p.get("tags", []),
            sources=p.get("sources", []),
            merge=p.get("merge", True),
        )
        for p in data.get("pages", [])
    ]
    return CaptureSpec(
        session_summary=data.get("session_summary", ""),
        tool=data.get("tool", "unknown"),
        pages=pages,
        log_kind=data.get("log_kind", "capture"),
        log_title=data.get("log_title"),
    )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_TYPE_DIRS: dict[str, str] = {
    "entity": "wiki/entities",
    "concept": "wiki/concepts",
    "decision": "wiki/concepts/decisions",
    "source": "wiki/sources",
    "analysis": "wiki/analyses",
}


def _resolve_page_path(wiki: Any, ps: PageSpec) -> str:
    if ps.path:
        return ps.path.replace("\\", "/")
    base_dir = _TYPE_DIRS.get(ps.type, "wiki")
    slug = ps.slug or _to_slug(ps.title)
    return f"{base_dir}/{slug}.md"


def _write_new_page(abs_path: Path, ps: PageSpec, today: str, tool: str) -> None:
    fm_lines = [
        "---",
        f"type: {ps.type}",
        f"title: {ps.title}",
        f"slug: {ps.slug}",
        f"created: {today}",
        f"updated: {today}",
        f"source-tool: {tool}",
    ]
    if ps.tags:
        fm_lines.append(f"tags: [{', '.join(ps.tags)}]")
    if ps.sources:
        fm_lines.append(f"sources: [{', '.join(ps.sources)}]")
    fm_lines.append("---")

    body = ps.content.strip()
    if not body.startswith("#"):
        body = f"# {ps.title}\n\n{body}"

    abs_path.write_text("\n".join(fm_lines) + "\n\n" + body + "\n", encoding="utf-8")


def _append_to_page(abs_path: Path, ps: PageSpec, today: str) -> None:
    """Append new content as a dated section at the bottom of an existing page."""
    existing = abs_path.read_text(encoding="utf-8")

    # Update `updated:` in frontmatter if present.
    existing = re.sub(
        r"^(updated:\s*).*$",
        rf"\g<1>{today}",
        existing,
        flags=re.MULTILINE,
    )

    addition = ps.content.strip()
    if addition:
        existing = existing.rstrip() + f"\n\n<!-- captured: {today} -->\n\n{addition}\n"

    abs_path.write_text(existing, encoding="utf-8")


def _to_slug(text: str) -> str:
    s = text.lower().strip()
    s = re.sub(r"[^a-z0-9]+", "-", s)
    return s.strip("-")
