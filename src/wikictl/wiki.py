"""The Wiki class — the public API. All operations return plain data."""

from __future__ import annotations

import importlib.resources as pkg_resources
import shutil
import subprocess
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

from wikictl import log as wlog
from wikictl.config import DEFAULT_CONFIG_TOML, WikiConfig
from wikictl.graph import Graph, PageRow
from wikictl.lint import LintIssue, LintReport, run_lint
from wikictl.parser import (
    extract_candidate_entities,
    parse_file,
    parse_text,
)
from wikictl.search import Search, SearchHit


@dataclass
class StatusInfo:
    wiki_dir: str
    page_counts: dict[str, int]
    source_count: int
    last_ingest: str | None
    orphan_count: int
    contradiction_count: int
    stale_count: int
    raw_total: int
    raw_ingested: int
    raw_pending: int


@dataclass
class AffectedHit:
    path: str
    score: float
    reason: str
    title: str
    type: str | None


@dataclass
class GraphNode:
    path: str
    title: str
    type: str | None
    outbound: list[str] = field(default_factory=list)
    inbound: list[str] = field(default_factory=list)


class WikiNotFoundError(RuntimeError):
    pass


def find_wiki_root(start: Path) -> Path:
    """Walk up from *start* looking for a .wiki/ directory.

    If the ``WIKI_DIR`` environment variable is set it is used directly,
    bypassing the walk-up search entirely.  This lets you point every tool
    at a single centralised vault without passing ``--wiki-dir`` everywhere::

        # PowerShell profile / .bashrc
        $env:WIKI_DIR = "C:/Users/you/brain"
        export WIKI_DIR="$HOME/brain"
    """
    import os
    env_dir = os.environ.get("WIKI_DIR")
    if env_dir:
        candidate = Path(env_dir).resolve()
        if (candidate / ".wiki").is_dir():
            return candidate
        raise WikiNotFoundError(
            f"WIKI_DIR is set to '{env_dir}' but no .wiki/ directory found there. "
            "Run `wikictl init` in that directory first."
        )
    p = start.resolve()
    for candidate in [p, *p.parents]:
        if (candidate / ".wiki").is_dir():
            return candidate
    raise WikiNotFoundError(
        f"No .wiki/ directory found at or above {start}. "
        "Run `wikictl init <path>` first, or set the WIKI_DIR environment variable."
    )


class Wiki:
    """High-level wiki operations. All methods return structured data."""

    def __init__(self, wiki_dir: Path) -> None:
        self.wiki_dir = wiki_dir.resolve()
        if not (self.wiki_dir / ".wiki").exists():
            raise WikiNotFoundError(
                f"Not a wiki directory (missing .wiki/): {self.wiki_dir}"
            )
        self.config = WikiConfig.load(self.wiki_dir)
        self.cache_path = self.wiki_dir / ".wiki" / "cache.db"
        self._graph: Graph | None = None
        self._search: Search | None = None

    # ------------------------------------------------------------------
    # Lifecycle helpers
    # ------------------------------------------------------------------
    @property
    def graph(self) -> Graph:
        if self._graph is None:
            self._graph = Graph(self.wiki_dir, self.cache_path)
            if self._is_cache_empty():
                self._graph.reindex(
                    self.wiki_dir / self.config.paths.wiki,
                    self.wiki_dir / self.config.paths.raw,
                )
        return self._graph

    def _is_cache_empty(self) -> bool:
        assert self._graph is not None
        row = self._graph.conn.execute(
            "SELECT COUNT(*) FROM pages"
        ).fetchone()
        return int(row[0]) == 0

    def _invalidate_search(self) -> None:
        self._search = None

    def _get_search(self, include_raw: bool = False) -> Search:
        if self._search is None or include_raw:
            self._search = Search.from_graph(
                self.graph,
                include_raw=include_raw,
                raw_dir=self.config.paths.raw,
            )
        return self._search

    @property
    def wiki_subdir(self) -> Path:
        return self.wiki_dir / self.config.paths.wiki

    @property
    def raw_subdir(self) -> Path:
        return self.wiki_dir / self.config.paths.raw

    # ------------------------------------------------------------------
    # 1. init (classmethod — called before a Wiki instance exists)
    # ------------------------------------------------------------------
    @classmethod
    def init(
        cls,
        path: Path,
        *,
        git: bool = True,
        obsidian: bool = False,
    ) -> "Wiki":
        path = path.resolve()
        path.mkdir(parents=True, exist_ok=True)

        (path / ".wiki").mkdir(exist_ok=True)
        (path / ".wiki" / "config.toml").write_text(
            DEFAULT_CONFIG_TOML, encoding="utf-8"
        )

        # Scaffold directories.
        for sub in (
            "raw",
            "raw/assets",
            "wiki",
            "wiki/entities",
            "wiki/concepts",
            "wiki/concepts/decisions",
            "wiki/sources",
            "wiki/analyses",
        ):
            (path / sub).mkdir(parents=True, exist_ok=True)

        # Write .gitignore.
        gitignore = path / ".gitignore"
        gitignore_lines = [".wiki/cache.db"]
        if obsidian:
            # workspace.json holds machine-local UI state — should not be tracked.
            gitignore_lines.append(".obsidian/workspace.json")
            gitignore_lines.append(".obsidian/workspace-mobile.json")
        if not gitignore.exists():
            gitignore.write_text("\n".join(gitignore_lines) + "\n", encoding="utf-8")

        # Copy templates.
        _copy_templates(path)

        # Seed wiki/index.md, wiki/log.md, wiki/overview.md if missing.
        today = date.today().isoformat()
        for name, content in _seed_pages(today).items():
            target = path / name
            if not target.exists():
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(content, encoding="utf-8")

        # Optional: scaffold an Obsidian-friendly .obsidian/ config.
        if obsidian:
            _scaffold_obsidian_config(path)

        if git and not (path / ".git").exists():
            try:
                subprocess.run(
                    ["git", "init", "-q"], cwd=path, check=False,
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                )
            except FileNotFoundError:
                pass

        return cls(path)

    # ------------------------------------------------------------------
    # 2. status
    # ------------------------------------------------------------------
    def status(self) -> StatusInfo:
        pages = self.graph.all_pages()
        counts: dict[str, int] = {}
        for p in pages:
            t = p.type or "untyped"
            counts[t] = counts.get(t, 0) + 1

        last_ingest: str | None = None
        log_path = self.wiki_subdir / "log.md"
        if log_path.exists():
            entries = wlog.parse_log(log_path.read_text(encoding="utf-8"))
            ingests = [e for e in entries if e.kind == "ingest"]
            if ingests:
                last_ingest = ingests[-1].timestamp

        contradictions = self.contradictions()
        orphans = self.orphans()
        stale = [
            i for i in run_lint(
                self.wiki_dir, self.graph,
                stale_days=self.config.lint.stale_days,
            ).issues
            if i.kind == "stale"
        ]
        raw = self.graph.raw_sources()
        raw_ingested = sum(1 for r in raw if r["ingested"])

        return StatusInfo(
            wiki_dir=str(self.wiki_dir),
            page_counts=counts,
            source_count=counts.get("source", 0),
            last_ingest=last_ingest,
            orphan_count=len(orphans),
            contradiction_count=len(contradictions),
            stale_count=len(stale),
            raw_total=len(raw),
            raw_ingested=raw_ingested,
            raw_pending=len(raw) - raw_ingested,
        )

    # ------------------------------------------------------------------
    # 3. index — regenerate wiki/index.md
    # ------------------------------------------------------------------
    def index(self) -> Path:
        pages = self.graph.all_pages()
        pages.sort(key=lambda p: (p.type or "zzz", p.path))
        buckets: dict[str, list[PageRow]] = {}
        for p in pages:
            if p.path.endswith("/index.md") or p.path.endswith("/log.md"):
                continue
            buckets.setdefault(p.type or "untyped", []).append(p)

        lines: list[str] = []
        lines.append("---")
        lines.append("type: index")
        lines.append("title: Index")
        lines.append("slug: index")
        lines.append(f"updated: {date.today().isoformat()}")
        lines.append("---\n")
        lines.append("# Index\n")
        lines.append(
            "_Auto-generated by `wikictl index`. "
            "Do not edit manually — it will be overwritten._\n"
        )

        order = ["overview", "entity", "concept", "source", "analysis"]
        seen: set[str] = set()
        for t in order + sorted(buckets.keys()):
            if t in seen or t not in buckets:
                continue
            seen.add(t)
            lines.append(f"\n## {t.capitalize()}\n")
            for p in sorted(buckets[t], key=lambda x: x.title.lower()):
                summary = _one_line_summary(self.wiki_dir, p)
                link = f"[[{_wikilink_target(p.path)}|{p.title}]]"
                if summary:
                    lines.append(f"- {link} — {summary}")
                else:
                    lines.append(f"- {link}")

        target = self.wiki_subdir / "index.md"
        target.write_text("\n".join(lines) + "\n", encoding="utf-8")
        # Refresh cache for the index file itself.
        self.graph.update_page(target)
        return target

    # ------------------------------------------------------------------
    # 4. search
    # ------------------------------------------------------------------
    def search(
        self,
        query: str,
        *,
        type_filter: str | None = None,
        limit: int = 10,
        include_raw: bool = False,
    ) -> list[SearchHit]:
        search = self._get_search(include_raw=include_raw)
        return search.query(query, type_filter=type_filter, limit=limit)

    # ------------------------------------------------------------------
    # 5. affected
    # ------------------------------------------------------------------
    def affected(
        self,
        source_path: Path,
        *,
        limit: int = 20,
    ) -> list[AffectedHit]:
        source_path = Path(source_path)
        if not source_path.is_absolute():
            source_path = (self.wiki_dir / source_path).resolve()
        if not source_path.exists():
            raise FileNotFoundError(source_path)

        try:
            text = source_path.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            text = ""

        # Limit query text size so BM25 query isn't dominated by boilerplate.
        query_text = text[:20000]

        # BM25 pass over wiki pages.
        search = self._get_search(include_raw=False)
        bm25_hits = search.query(query_text, limit=limit * 2)

        # Entity candidate pass.
        candidates = extract_candidate_entities(query_text)
        cand_slugs = {_to_slug(c) for c in candidates}

        by_path: dict[str, AffectedHit] = {}
        for h in bm25_hits:
            by_path[h.path] = AffectedHit(
                path=h.path,
                score=h.score,
                reason=f"BM25 match (score={h.score:.2f})",
                title=h.title,
                type=h.type,
            )

        for page in self.graph.all_pages():
            if page.slug and page.slug in cand_slugs:
                if page.path in by_path:
                    existing = by_path[page.path]
                    existing.score += 5.0
                    existing.reason = f"Entity slug match + {existing.reason}"
                else:
                    by_path[page.path] = AffectedHit(
                        path=page.path,
                        score=5.0,
                        reason=f"Entity slug match ('{page.slug}')",
                        title=page.title,
                        type=page.type,
                    )

        result = sorted(by_path.values(), key=lambda h: h.score, reverse=True)
        return result[:limit]

    # ------------------------------------------------------------------
    # 6. backlinks
    # ------------------------------------------------------------------
    def backlinks(self, page: str) -> list[dict[str, Any]]:
        rel = self._resolve_page_path(page)
        return self.graph.backlinks(rel)

    # ------------------------------------------------------------------
    # 7. orphans
    # ------------------------------------------------------------------
    def orphans(self) -> list[PageRow]:
        return self.graph.orphans()

    # ------------------------------------------------------------------
    # 8. graph
    # ------------------------------------------------------------------
    def neighborhood(self, page: str, depth: int = 1) -> dict[str, GraphNode]:
        rel = self._resolve_page_path(page)
        nodes: dict[str, GraphNode] = {}
        frontier = {rel}
        for _ in range(max(0, depth) + 1):
            new_frontier: set[str] = set()
            for p in frontier:
                if p in nodes:
                    continue
                row = self.graph.get_page(p)
                title = row.title if row else p
                ptype = row.type if row else None
                outbound = [
                    str(r["target_path"])
                    for r in self.graph.outbound(p)
                    if r["target_path"] is not None
                ]
                inbound = [str(r["source_path"]) for r in self.graph.backlinks(p)]
                nodes[p] = GraphNode(
                    path=p, title=title, type=ptype,
                    outbound=outbound, inbound=inbound,
                )
                new_frontier.update(outbound)
                new_frontier.update(inbound)
            frontier = new_frontier - set(nodes)
            if not frontier:
                break
        return nodes

    # ------------------------------------------------------------------
    # 9. contradictions
    # ------------------------------------------------------------------
    def contradictions(self) -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []
        for page in self.graph.all_pages():
            abs_path = self.wiki_dir / page.path
            if not abs_path.exists():
                continue
            parsed = parse_file(abs_path, self.wiki_dir)
            for c in parsed.contradictions:
                results.append(
                    {
                        "path": page.path,
                        "line": c.line,
                        "text": c.text,
                        "context": _line_context(parsed.body, c.line),
                    }
                )
        return results

    # ------------------------------------------------------------------
    # 10. uncited
    # ------------------------------------------------------------------
    def uncited(self) -> list[dict[str, Any]]:
        report = run_lint(
            self.wiki_dir, self.graph,
            stale_days=self.config.lint.stale_days,
        )
        return [
            {"path": i.path, "line": i.line, "sentence": i.message}
            for i in report.issues
            if i.kind == "uncited"
        ]

    # ------------------------------------------------------------------
    # 11. log / 12. log-append
    # ------------------------------------------------------------------
    def log(
        self,
        *,
        tail: int | None = None,
        since: str | None = None,
        grep: str | None = None,
    ) -> list[wlog.LogEntry]:
        log_path = self.wiki_subdir / "log.md"
        if not log_path.exists():
            return []
        entries = wlog.parse_log(log_path.read_text(encoding="utf-8"))
        return wlog.filter_entries(entries, tail=tail, since=since, grep=grep)

    def log_append(
        self,
        kind: str,
        title: str,
        *,
        body: str | None = None,
        pages: list[str] | None = None,
    ) -> wlog.LogEntry:
        log_path = self.wiki_subdir / "log.md"
        log_path.parent.mkdir(parents=True, exist_ok=True)
        return wlog.append_entry(
            log_path, kind=kind, title=title, body=body, pages=pages
        )

    # ------------------------------------------------------------------
    # 13. lint
    # ------------------------------------------------------------------
    def lint(self) -> LintReport:
        return run_lint(
            self.wiki_dir, self.graph,
            stale_days=self.config.lint.stale_days,
        )

    # ------------------------------------------------------------------
    # 14. reindex
    # ------------------------------------------------------------------
    def reindex(self) -> dict[str, int]:
        stats = self.graph.reindex(self.wiki_subdir, self.raw_subdir)
        self._invalidate_search()
        return stats

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _resolve_page_path(self, page: str) -> str:
        p = page.strip().replace("\\", "/")
        if (self.wiki_dir / p).exists():
            return p
        # Try with .md suffix.
        if not p.endswith(".md") and (self.wiki_dir / f"{p}.md").exists():
            return f"{p}.md"
        # Try wiki/ prefix.
        if not p.startswith("wiki/") and (self.wiki_dir / "wiki" / p).exists():
            return f"wiki/{p}"
        if not p.startswith("wiki/") and not p.endswith(".md") and (
            self.wiki_dir / "wiki" / f"{p}.md"
        ).exists():
            return f"wiki/{p}.md"
        # Fallback: search by slug.
        for row in self.graph.all_pages():
            if row.slug == p.rstrip(".md"):
                return row.path
        return p  # let caller get empty results


def _copy_templates(wiki_path: Path) -> None:
    templates = pkg_resources.files("wikictl").joinpath("templates")
    claude_src = templates.joinpath("CLAUDE.md")
    target = wiki_path / "CLAUDE.md"
    if not target.exists():
        target.write_text(claude_src.read_text(encoding="utf-8"), encoding="utf-8")
    pages_src = templates.joinpath("pages")
    pages_target = wiki_path / ".wiki" / "templates"
    pages_target.mkdir(parents=True, exist_ok=True)
    for item in pages_src.iterdir():
        dst = pages_target / item.name
        if not dst.exists():
            dst.write_text(item.read_text(encoding="utf-8"), encoding="utf-8")


def _seed_pages(today: str) -> dict[str, str]:
    return {
        "wiki/index.md": (
            "---\n"
            "type: index\n"
            "title: Index\n"
            "slug: index\n"
            f"updated: {today}\n"
            "---\n\n"
            "# Index\n\n"
            "_Run `wikictl index` to regenerate this file._\n"
        ),
        "wiki/log.md": (
            "---\n"
            "type: log\n"
            "title: Log\n"
            "slug: log\n"
            f"updated: {today}\n"
            "---\n\n"
            "# Log\n\n"
            "_Append-only. New entries go at the bottom._\n"
        ),
        "wiki/overview.md": (
            "---\n"
            "type: overview\n"
            "title: Overview\n"
            "slug: overview\n"
            f"created: {today}\n"
            f"updated: {today}\n"
            "---\n\n"
            "# Overview\n\n"
            "This is the top-level narrative of the wiki. "
            "Claude Code maintains this page as the synthesis evolves. "
            "It should answer: *what does this wiki know about, as of today?*\n"
        ),
    }


def _one_line_summary(wiki_dir: Path, page: PageRow) -> str:
    # Use first paragraph from the body.
    body = page.body
    for para in body.split("\n\n"):
        stripped = para.strip()
        if not stripped:
            continue
        if stripped.startswith("#"):
            continue
        # Strip markdown, wikilinks.
        import re
        clean = re.sub(r"\[\[([^\]\|]+)\|?([^\]]*)\]\]", lambda m: m.group(2) or m.group(1), stripped)
        clean = re.sub(r"\[\^src:[^\]]+\]", "", clean)
        clean = clean.replace("\n", " ")
        if len(clean) > 140:
            clean = clean[:137] + "…"
        return clean
    return ""


def _wikilink_target(rel_path: str) -> str:
    # Strip the `.md` and the `wiki/` prefix for neater links.
    p = rel_path
    if p.startswith("wiki/"):
        p = p[len("wiki/"):]
    if p.endswith(".md"):
        p = p[:-3]
    return p


def _line_context(body: str, line_no: int, radius: int = 2) -> str:
    lines = body.splitlines()
    lo = max(0, line_no - radius - 1)
    hi = min(len(lines), line_no + radius)
    return "\n".join(lines[lo:hi])


def _to_slug(text: str) -> str:
    import re
    s = text.lower().strip()
    s = re.sub(r"[^a-z0-9]+", "-", s)
    return s.strip("-")


def _scaffold_obsidian_config(wiki_path: Path) -> None:
    """Write a minimal .obsidian/ config so the vault opens cleanly in Obsidian.

    Hides the wikictl cache directory from Obsidian's file explorer, points
    attachments at raw/assets/, and pre-creates empty plugin lists so
    first-launch isn't noisy.
    """
    import json

    obsidian_dir = wiki_path / ".obsidian"
    obsidian_dir.mkdir(exist_ok=True)

    app_json = obsidian_dir / "app.json"
    if not app_json.exists():
        app_config = {
            "attachmentFolderPath": "raw/assets",
            "alwaysUpdateLinks": True,
            "newFileLocation": "folder",
            "newFileFolderPath": "wiki",
            "userIgnoreFilters": [
                ".wiki/",
                "raw/assets/",
            ],
        }
        app_json.write_text(
            json.dumps(app_config, indent=2) + "\n", encoding="utf-8"
        )

    appearance_json = obsidian_dir / "appearance.json"
    if not appearance_json.exists():
        appearance_json.write_text(
            json.dumps({}, indent=2) + "\n", encoding="utf-8"
        )

    community_plugins = obsidian_dir / "community-plugins.json"
    if not community_plugins.exists():
        community_plugins.write_text("[]\n", encoding="utf-8")

    core_plugins = obsidian_dir / "core-plugins.json"
    if not core_plugins.exists():
        # Sensible defaults: enable the plugins almost everyone wants.
        defaults = [
            "file-explorer", "global-search", "switcher", "graph", "backlink",
            "outgoing-link", "tag-pane", "page-preview", "daily-notes",
            "templates", "note-composer", "command-palette", "outline",
            "word-count", "file-recovery",
        ]
        core_plugins.write_text(
            json.dumps(defaults, indent=2) + "\n", encoding="utf-8"
        )
