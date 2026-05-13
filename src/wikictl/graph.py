"""SQLite-backed link graph + page cache."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from wikictl.parser import ParsedPage, parse_file, resolve_wikilink

SCHEMA = """
CREATE TABLE IF NOT EXISTS pages (
    path TEXT PRIMARY KEY,
    type TEXT,
    title TEXT,
    slug TEXT,
    created TEXT,
    updated TEXT,
    sources_json TEXT,
    tags_json TEXT,
    body TEXT,
    mtime REAL
);
CREATE INDEX IF NOT EXISTS idx_pages_type ON pages(type);
CREATE INDEX IF NOT EXISTS idx_pages_slug ON pages(slug);

CREATE TABLE IF NOT EXISTS links (
    source_path TEXT,
    target_path TEXT,
    target_raw TEXT,
    line INTEGER,
    PRIMARY KEY (source_path, target_path, target_raw, line)
);
CREATE INDEX IF NOT EXISTS idx_links_target ON links(target_path);

CREATE TABLE IF NOT EXISTS raw_sources (
    path TEXT PRIMARY KEY,
    mtime REAL,
    ingested INTEGER,
    source_page TEXT
);

CREATE TABLE IF NOT EXISTS meta (
    key TEXT PRIMARY KEY,
    value TEXT
);
"""


@dataclass
class PageRow:
    path: str
    type: str | None
    title: str
    slug: str
    created: str | None
    updated: str | None
    sources: list[str]
    tags: list[str]
    body: str
    mtime: float


def open_db(cache_path: Path) -> sqlite3.Connection:
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(cache_path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def _iter_markdown(root: Path) -> Iterable[Path]:
    for p in root.rglob("*.md"):
        if p.is_file():
            yield p


class Graph:
    """Link graph + page cache over a wiki directory."""

    def __init__(self, wiki_dir: Path, cache_path: Path) -> None:
        self.wiki_dir = wiki_dir
        self.cache_path = cache_path
        self.conn = open_db(cache_path)

    # ------------------------------------------------------------------
    # Reindex
    # ------------------------------------------------------------------
    def reindex(
        self,
        wiki_subdir: Path,
        raw_subdir: Path,
    ) -> dict[str, int]:
        """Full rebuild of the cache.

        Walks all markdown under `wiki_subdir` and all files under `raw_subdir`.
        Returns counts of pages/links/raw sources indexed.
        """
        conn = self.conn
        conn.execute("DELETE FROM pages")
        conn.execute("DELETE FROM links")
        conn.execute("DELETE FROM raw_sources")

        parsed: list[ParsedPage] = []
        if wiki_subdir.exists():
            for md in _iter_markdown(wiki_subdir):
                parsed.append(parse_file(md, self.wiki_dir))

        # Also include top-level markdown files (CLAUDE.md excluded by convention).
        for md in self.wiki_dir.glob("*.md"):
            # Top-level pages like README.md are ignored; CLAUDE.md is schema.
            continue

        known_paths = {p.rel_path for p in parsed}
        slug_index: dict[str, str] = {}
        for p in parsed:
            if p.slug:
                slug_index.setdefault(p.slug, p.rel_path)

        for p in parsed:
            mtime = p.path.stat().st_mtime
            conn.execute(
                """
                INSERT OR REPLACE INTO pages
                (path, type, title, slug, created, updated,
                 sources_json, tags_json, body, mtime)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    p.rel_path,
                    p.type,
                    p.title,
                    p.slug,
                    _date_to_str(p.frontmatter.get("created")),
                    _date_to_str(p.frontmatter.get("updated")),
                    json.dumps(p.sources),
                    json.dumps(p.tags),
                    p.body,
                    mtime,
                ),
            )
            for link in p.wikilinks:
                target = resolve_wikilink(link.target, known_paths, slug_index)
                conn.execute(
                    """
                    INSERT OR IGNORE INTO links
                    (source_path, target_path, target_raw, line)
                    VALUES (?, ?, ?, ?)
                    """,
                    (p.rel_path, target, link.target, link.line),
                )

        raw_count = 0
        if raw_subdir.exists():
            ingested_map = self._ingested_map(parsed)
            for rp in raw_subdir.rglob("*"):
                if not rp.is_file():
                    continue
                rel = rp.relative_to(self.wiki_dir).as_posix()
                ingested = rel in ingested_map
                conn.execute(
                    """
                    INSERT OR REPLACE INTO raw_sources
                    (path, mtime, ingested, source_page)
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        rel,
                        rp.stat().st_mtime,
                        1 if ingested else 0,
                        ingested_map.get(rel),
                    ),
                )
                raw_count += 1

        conn.commit()
        return {
            "pages": len(parsed),
            "links": conn.execute("SELECT COUNT(*) FROM links").fetchone()[0],
            "raw_sources": raw_count,
        }

    def _ingested_map(self, pages: list[ParsedPage]) -> dict[str, str]:
        """Map raw-source rel-path → sources page rel-path.

        A sources page is ingested iff its frontmatter `sources` field lists
        one or more raw paths (or raw slugs). We accept either `raw/foo.md`
        or bare stems resolved to `raw/<stem>.*`.
        """
        raw_files: dict[str, str] = {}
        raw_root = self.wiki_dir / "raw"
        if raw_root.exists():
            for rp in raw_root.rglob("*"):
                if rp.is_file():
                    rel = rp.relative_to(self.wiki_dir).as_posix()
                    raw_files[rel] = rel
                    raw_files[rp.stem] = rel
                    raw_files[rp.name] = rel

        mapping: dict[str, str] = {}
        for page in pages:
            if page.type != "source":
                continue
            for s in page.sources:
                if s in raw_files:
                    mapping[raw_files[s]] = page.rel_path
        return mapping

    # ------------------------------------------------------------------
    # Incremental update
    # ------------------------------------------------------------------
    def update_page(self, path: Path) -> None:
        """Re-index a single markdown page (cache invalidation by mtime)."""
        rel = path.relative_to(self.wiki_dir).as_posix()
        if not path.exists():
            self.conn.execute("DELETE FROM pages WHERE path=?", (rel,))
            self.conn.execute("DELETE FROM links WHERE source_path=?", (rel,))
            self.conn.commit()
            return
        mtime = path.stat().st_mtime
        row = self.conn.execute(
            "SELECT mtime FROM pages WHERE path=?", (rel,)
        ).fetchone()
        if row and abs(row["mtime"] - mtime) < 1e-6:
            return  # unchanged
        p = parse_file(path, self.wiki_dir)
        known_paths = {r["path"] for r in self.conn.execute("SELECT path FROM pages")}
        known_paths.add(rel)
        slug_index = {
            r["slug"]: r["path"]
            for r in self.conn.execute("SELECT slug, path FROM pages WHERE slug IS NOT NULL")
        }
        self.conn.execute(
            """
            INSERT OR REPLACE INTO pages
            (path, type, title, slug, created, updated,
             sources_json, tags_json, body, mtime)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                p.rel_path, p.type, p.title, p.slug,
                _date_to_str(p.frontmatter.get("created")),
                _date_to_str(p.frontmatter.get("updated")),
                json.dumps(p.sources), json.dumps(p.tags),
                p.body, mtime,
            ),
        )
        self.conn.execute("DELETE FROM links WHERE source_path=?", (rel,))
        for link in p.wikilinks:
            target = resolve_wikilink(link.target, known_paths, slug_index)
            self.conn.execute(
                """
                INSERT OR IGNORE INTO links
                (source_path, target_path, target_raw, line)
                VALUES (?, ?, ?, ?)
                """,
                (rel, target, link.target, link.line),
            )
        self.conn.commit()

    # ------------------------------------------------------------------
    # Queries
    # ------------------------------------------------------------------
    def all_pages(self) -> list[PageRow]:
        rows = self.conn.execute("SELECT * FROM pages").fetchall()
        return [_row_to_pagerow(r) for r in rows]

    def get_page(self, rel_path: str) -> PageRow | None:
        row = self.conn.execute(
            "SELECT * FROM pages WHERE path=?", (rel_path,)
        ).fetchone()
        return _row_to_pagerow(row) if row else None

    def backlinks(self, rel_path: str) -> list[dict[str, object]]:
        rows = self.conn.execute(
            """
            SELECT source_path, target_raw, line
            FROM links
            WHERE target_path=?
            ORDER BY source_path, line
            """,
            (rel_path,),
        ).fetchall()
        return [dict(r) for r in rows]

    def outbound(self, rel_path: str) -> list[dict[str, object]]:
        rows = self.conn.execute(
            """
            SELECT target_path, target_raw, line
            FROM links
            WHERE source_path=?
            ORDER BY line
            """,
            (rel_path,),
        ).fetchall()
        return [dict(r) for r in rows]

    def orphans(self, exclude_types: Iterable[str] = ("index", "log", "overview")) -> list[PageRow]:
        placeholders = ",".join("?" for _ in exclude_types)
        params: list[object] = list(exclude_types)
        query = f"""
            SELECT p.* FROM pages p
            WHERE p.path NOT IN (
                SELECT DISTINCT target_path FROM links
                WHERE target_path IS NOT NULL
            )
            AND (p.type IS NULL OR p.type NOT IN ({placeholders}))
            ORDER BY p.path
        """ if exclude_types else """
            SELECT p.* FROM pages p
            WHERE p.path NOT IN (
                SELECT DISTINCT target_path FROM links
                WHERE target_path IS NOT NULL
            )
            ORDER BY p.path
        """
        rows = self.conn.execute(query, params).fetchall()
        return [_row_to_pagerow(r) for r in rows]

    def unresolved_links(self) -> list[dict[str, object]]:
        rows = self.conn.execute(
            """
            SELECT source_path, target_raw, line
            FROM links
            WHERE target_path IS NULL
            ORDER BY source_path, line
            """
        ).fetchall()
        return [dict(r) for r in rows]

    def raw_sources(self) -> list[dict[str, object]]:
        rows = self.conn.execute(
            "SELECT * FROM raw_sources ORDER BY path"
        ).fetchall()
        return [dict(r) for r in rows]

    def close(self) -> None:
        self.conn.close()


def _date_to_str(value: object) -> str | None:
    if value is None:
        return None
    return str(value)


def _row_to_pagerow(row: sqlite3.Row) -> PageRow:
    return PageRow(
        path=row["path"],
        type=row["type"],
        title=row["title"],
        slug=row["slug"],
        created=row["created"],
        updated=row["updated"],
        sources=json.loads(row["sources_json"] or "[]"),
        tags=json.loads(row["tags_json"] or "[]"),
        body=row["body"] or "",
        mtime=row["mtime"] or 0.0,
    )
