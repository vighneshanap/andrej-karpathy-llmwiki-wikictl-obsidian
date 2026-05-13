"""FastMCP server — exposes wiki operations as MCP tools."""

from __future__ import annotations

import dataclasses
from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP

from wikictl.wiki import Wiki, WikiNotFoundError, find_wiki_root


def _serialize(obj: Any) -> Any:
    if dataclasses.is_dataclass(obj) and not isinstance(obj, type):
        return {k: _serialize(v) for k, v in dataclasses.asdict(obj).items()}
    if isinstance(obj, list):
        return [_serialize(x) for x in obj]
    if isinstance(obj, dict):
        return {k: _serialize(v) for k, v in obj.items()}
    if isinstance(obj, Path):
        return str(obj)
    return obj


def _resolve(wiki_dir: str | None) -> Wiki:
    start = Path(wiki_dir) if wiki_dir else Path.cwd()
    root = find_wiki_root(start)
    return Wiki(root)


def build_server(
    default_wiki_dir: Path | None = None,
    tool_prefix: str = "",
) -> FastMCP:
    """Construct the MCP server.

    ``tool_prefix`` lets you namespace tool names so multiple wikictl MCP
    servers can coexist in the same client without colliding (e.g. the
    hybrid pattern: one for the central brain, one for the project wiki).

    With ``tool_prefix="project_"`` the tools are exposed as
    ``project_wiki_search``, ``project_wiki_capture``, etc. instead of the
    default ``wiki_search``, ``wiki_capture``.
    """
    server_name = f"wikictl-{tool_prefix.rstrip('_')}" if tool_prefix else "wikictl"
    mcp = FastMCP(server_name)

    def _name(suffix: str) -> str:
        return f"{tool_prefix}{suffix}"

    def _wiki(arg: str | None) -> Wiki:
        if arg:
            return _resolve(arg)
        if default_wiki_dir is not None:
            return Wiki(default_wiki_dir)
        return _resolve(None)

    @mcp.tool(name=_name("wiki_status"))
    def wiki_status(wiki_dir: str | None = None) -> dict[str, Any]:
        """Show wiki stats: page counts, sources, orphans, contradictions, stale pages."""
        return _serialize(_wiki(wiki_dir).status())

    @mcp.tool(name=_name("wiki_index"))
    def wiki_index(wiki_dir: str | None = None) -> dict[str, str]:
        """Regenerate wiki/index.md. Returns the path written."""
        path = _wiki(wiki_dir).index()
        return {"path": str(path)}

    @mcp.tool(name=_name("wiki_search"))
    def wiki_search(
        query: str,
        type: str | None = None,
        limit: int = 10,
        include_raw: bool = False,
        wiki_dir: str | None = None,
    ) -> list[dict[str, Any]]:
        """BM25 search over wiki pages. Returns ranked hits with snippets."""
        hits = _wiki(wiki_dir).search(
            query, type_filter=type, limit=limit, include_raw=include_raw,
        )
        return [_serialize(h) for h in hits]

    @mcp.tool(name=_name("wiki_affected"))
    def wiki_affected(
        source_path: str,
        limit: int = 20,
        wiki_dir: str | None = None,
    ) -> list[dict[str, Any]]:
        """Given a raw source, return wiki pages likely to need updates."""
        hits = _wiki(wiki_dir).affected(Path(source_path), limit=limit)
        return [_serialize(h) for h in hits]

    @mcp.tool(name=_name("wiki_backlinks"))
    def wiki_backlinks(
        page: str, wiki_dir: str | None = None,
    ) -> list[dict[str, Any]]:
        """List pages that link to the given page."""
        return _wiki(wiki_dir).backlinks(page)

    @mcp.tool(name=_name("wiki_orphans"))
    def wiki_orphans(wiki_dir: str | None = None) -> list[dict[str, Any]]:
        """Pages with zero inbound links."""
        return [_serialize(r) for r in _wiki(wiki_dir).orphans()]

    @mcp.tool(name=_name("wiki_graph"))
    def wiki_graph(
        page: str,
        depth: int = 1,
        wiki_dir: str | None = None,
    ) -> dict[str, Any]:
        """Return the local link neighborhood of a page."""
        nodes = _wiki(wiki_dir).neighborhood(page, depth=depth)
        return {k: _serialize(v) for k, v in nodes.items()}

    @mcp.tool(name=_name("wiki_contradictions"))
    def wiki_contradictions(
        wiki_dir: str | None = None,
    ) -> list[dict[str, Any]]:
        """List <!-- CONTRADICTION --> markers in the wiki."""
        return _wiki(wiki_dir).contradictions()

    @mcp.tool(name=_name("wiki_uncited"))
    def wiki_uncited(wiki_dir: str | None = None) -> list[dict[str, Any]]:
        """Flag claim-like sentences missing nearby citations."""
        return _wiki(wiki_dir).uncited()

    @mcp.tool(name=_name("wiki_log"))
    def wiki_log(
        tail: int | None = None,
        since: str | None = None,
        grep: str | None = None,
        wiki_dir: str | None = None,
    ) -> list[dict[str, Any]]:
        """Read log.md entries, filtered."""
        entries = _wiki(wiki_dir).log(tail=tail, since=since, grep=grep)
        return [_serialize(e) for e in entries]

    @mcp.tool(name=_name("wiki_log_append"))
    def wiki_log_append(
        kind: str,
        title: str,
        pages: list[str] | None = None,
        body: str | None = None,
        wiki_dir: str | None = None,
    ) -> dict[str, Any]:
        """Append a structured entry to log.md with the current timestamp."""
        e = _wiki(wiki_dir).log_append(kind, title, body=body, pages=pages)
        return _serialize(e)

    @mcp.tool(name=_name("wiki_lint"))
    def wiki_lint(wiki_dir: str | None = None) -> dict[str, Any]:
        """Run all health checks. Returns a report."""
        report = _wiki(wiki_dir).lint()
        return {
            "summary": report.summary(),
            "issues": [_serialize(i) for i in report.issues],
        }

    @mcp.tool(name=_name("wiki_reindex"))
    def wiki_reindex(wiki_dir: str | None = None) -> dict[str, int]:
        """Rebuild the SQLite cache from scratch."""
        return _wiki(wiki_dir).reindex()

    @mcp.tool(name=_name("wiki_init"))
    def wiki_init(path: str) -> dict[str, str]:
        """Scaffold a new wiki at the given path."""
        wiki = Wiki.init(Path(path))
        return {"wiki_dir": str(wiki.wiki_dir)}

    @mcp.tool(name=_name("wiki_capture"))
    def wiki_capture(
        spec_json: str,
        reveal: bool = False,
        wiki_dir: str | None = None,
    ) -> dict[str, Any]:
        """Persist an AI session into the wiki — create/update pages + append log entry.

        ``spec_json`` must be a JSON string with this shape::

            {
              "session_summary": "one-sentence description",
              "tool": "cursor",          // cursor | copilot | antigravity | ...
              "log_kind": "capture",     // capture | decision | ingest | review | ...
              "log_title": "optional override for the log entry title",
              "pages": [
                {
                  "type": "decision",   // entity | concept | decision | source | analysis
                  "title": "Use RS256 for JWT",
                  "slug": "use-rs256-for-jwt",
                  "content": "## Rationale\\n\\nRS256 allows...",
                  "tags": ["auth", "jwt"],
                  "sources": [],
                  "merge": true         // true = append to existing, false = overwrite
                }
              ]
            }

        ``reveal`` (default False): after capture, focus the first newly-written
        page in Obsidian if the official Obsidian CLI is installed and the app
        is running. Silent no-op otherwise — safe to leave on.

        Returns a summary of what was written/updated and any errors.
        Call this at the end of every meaningful work session to keep the wiki growing.
        """
        from wikictl.capture import parse_capture_json, capture_session
        try:
            spec = parse_capture_json(spec_json)
        except Exception as exc:
            return {"error": f"Invalid spec: {exc}", "pages_written": [], "pages_updated": []}
        wiki = _wiki(wiki_dir)
        result = capture_session(wiki, spec)
        from dataclasses import asdict
        out = asdict(result)
        if reveal:
            from wikictl.obsidian import reveal_in_obsidian
            first = (result.pages_written or result.pages_updated)
            out["revealed"] = bool(
                first and reveal_in_obsidian(
                    wiki.wiki_dir,
                    first[0],
                    vault_override=wiki.config.obsidian.vault_name or None,
                )
            )
        return out

    @mcp.tool(name=_name("wiki_obsidian_status"))
    def wiki_obsidian_status(wiki_dir: str | None = None) -> dict[str, Any]:
        """Report Obsidian CLI presence, app status, vault name, and sample URI.

        Useful for an agent to decide whether to try `wiki_capture(reveal=true)`
        or to suggest the user install / launch Obsidian.
        """
        from wikictl.obsidian import status_report, status_to_dict
        wiki = _wiki(wiki_dir)
        return status_to_dict(
            status_report(
                wiki.wiki_dir,
                vault_override=wiki.config.obsidian.vault_name or None,
            )
        )

    @mcp.tool(name=_name("wiki_open"))
    def wiki_open(
        page: str | None = None,
        vault: str | None = None,
        uri_only: bool = False,
        dry_run: bool = False,
        wiki_dir: str | None = None,
    ) -> dict[str, Any]:
        """Open the vault (or a specific page) in Obsidian.

        Returns details of the launch (method, target, success). With
        ``dry_run=true``, returns the planned action without launching.
        """
        from wikictl.obsidian import open_in_obsidian
        wiki = _wiki(wiki_dir)
        page_rel: str | None = None
        if page:
            page_rel = wiki._resolve_page_path(page)
            if not (wiki.wiki_dir / page_rel).exists():
                page_rel = None
        result = open_in_obsidian(
            wiki.wiki_dir,
            page_rel,
            vault_override=vault or wiki.config.obsidian.vault_name or None,
            prefer_cli=not uri_only,
            dry_run=dry_run,
        )
        return {
            "method": result.method,
            "target": result.target,
            "launched": result.launched,
            "error": result.error,
            "page": page_rel,
        }

    return mcp


def run_stdio(default_wiki_dir: Path | None, tool_prefix: str = "") -> None:
    mcp = build_server(default_wiki_dir, tool_prefix=tool_prefix)
    mcp.run()
