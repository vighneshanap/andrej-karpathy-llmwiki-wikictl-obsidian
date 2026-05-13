"""Parse markdown pages: frontmatter, wikilinks, footnote citations, headings."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import frontmatter

# [[path/to/page]] or [[path/to/page|alias]] — capture target + optional alias.
_WIKILINK_RE = re.compile(r"\[\[([^\]\|\n]+?)(?:\|([^\]\n]+?))?\]\]")

# [^src:slug] — footnote-style source citation.
_CITATION_RE = re.compile(r"\[\^src:([A-Za-z0-9][A-Za-z0-9._\-]*)\]")

# HTML-comment contradiction marker.
_CONTRADICTION_RE = re.compile(r"<!--\s*CONTRADICTION[^>]*-->", re.IGNORECASE)

# Match # / ## / ### … headings.
_HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$", re.MULTILINE)


@dataclass
class WikiLink:
    target: str  # page target (without #section / ^block-id fragment)
    alias: str | None
    line: int  # 1-indexed
    fragment: str | None = None  # "#section" or "^block-id" suffix, if any
    raw_target: str = ""         # original target text including fragment

    def __post_init__(self) -> None:
        if not self.raw_target:
            self.raw_target = (
                f"{self.target}{self.fragment}" if self.fragment else self.target
            )


@dataclass
class Citation:
    slug: str
    line: int


@dataclass
class Contradiction:
    line: int
    text: str


@dataclass
class Heading:
    level: int
    text: str
    line: int


@dataclass
class ParsedPage:
    """A parsed markdown page with frontmatter + link/citation info."""

    path: Path                    # absolute filesystem path
    rel_path: str                 # relative to wiki root, POSIX-style
    raw_text: str
    body: str                     # text without frontmatter
    frontmatter: dict[str, Any] = field(default_factory=dict)
    wikilinks: list[WikiLink] = field(default_factory=list)
    citations: list[Citation] = field(default_factory=list)
    contradictions: list[Contradiction] = field(default_factory=list)
    headings: list[Heading] = field(default_factory=list)

    @property
    def type(self) -> str | None:
        value = self.frontmatter.get("type")
        return str(value) if value is not None else None

    @property
    def title(self) -> str:
        t = self.frontmatter.get("title")
        if t:
            return str(t)
        if self.headings:
            return self.headings[0].text
        return Path(self.rel_path).stem

    @property
    def slug(self) -> str:
        s = self.frontmatter.get("slug")
        if s:
            return str(s)
        return Path(self.rel_path).stem

    @property
    def sources(self) -> list[str]:
        v = self.frontmatter.get("sources") or []
        if isinstance(v, list):
            return [str(x) for x in v]
        return []

    @property
    def tags(self) -> list[str]:
        v = self.frontmatter.get("tags") or []
        if isinstance(v, list):
            return [str(x) for x in v]
        return []

    @property
    def first_paragraph(self) -> str:
        """First non-empty, non-heading paragraph of the body."""
        lines: list[str] = []
        in_para = False
        for line in self.body.splitlines():
            stripped = line.strip()
            if not stripped:
                if in_para:
                    break
                continue
            if stripped.startswith("#"):
                if in_para:
                    break
                continue
            in_para = True
            lines.append(stripped)
        return " ".join(lines)


def parse_text(raw: str, path: Path, rel_path: str) -> ParsedPage:
    """Parse a markdown string into a ParsedPage."""
    try:
        post = frontmatter.loads(raw)
        fm: dict[str, Any] = dict(post.metadata)
        body = post.content
    except Exception:
        fm = {}
        body = raw

    page = ParsedPage(
        path=path,
        rel_path=rel_path,
        raw_text=raw,
        body=body,
        frontmatter=fm,
    )

    # Build line-offset table for the body — we report body-line numbers.
    for match in _WIKILINK_RE.finditer(body):
        raw_target = match.group(1).strip()
        alias = match.group(2).strip() if match.group(2) else None
        line = body.count("\n", 0, match.start()) + 1
        target, fragment = _split_fragment(raw_target)
        page.wikilinks.append(
            WikiLink(
                target=target,
                alias=alias,
                line=line,
                fragment=fragment,
                raw_target=raw_target,
            )
        )

    for match in _CITATION_RE.finditer(body):
        slug = match.group(1).strip()
        line = body.count("\n", 0, match.start()) + 1
        page.citations.append(Citation(slug=slug, line=line))

    for match in _CONTRADICTION_RE.finditer(body):
        line = body.count("\n", 0, match.start()) + 1
        page.contradictions.append(
            Contradiction(line=line, text=match.group(0))
        )

    for match in _HEADING_RE.finditer(body):
        level = len(match.group(1))
        text = match.group(2).strip()
        line = body.count("\n", 0, match.start()) + 1
        page.headings.append(Heading(level=level, text=text, line=line))

    return page


def parse_file(path: Path, wiki_dir: Path) -> ParsedPage:
    raw = path.read_text(encoding="utf-8")
    rel = path.relative_to(wiki_dir).as_posix()
    return parse_text(raw, path=path, rel_path=rel)


def _split_fragment(raw_target: str) -> tuple[str, str | None]:
    """Split a wikilink target into (page_part, fragment_part).

    Returns ``(page, "#section")`` for ``page#section`` and
    ``(page, "^block-id")`` for ``page^block-id``. Fragment is ``None`` if
    neither marker is present. The fragment string includes the leading
    ``#`` or ``^`` so it can be re-attached losslessly.
    """
    s = raw_target.strip()
    # `#` always wins over `^` since Obsidian heading anchors are common.
    if "#" in s:
        page, frag = s.split("#", 1)
        return page, f"#{frag}" if frag else "#"
    if "^" in s:
        page, frag = s.split("^", 1)
        return page, f"^{frag}" if frag else "^"
    return s, None


def resolve_wikilink(
    target: str,
    known_paths: set[str],
    page_index_by_slug: dict[str, str],
) -> str | None:
    """Resolve a `[[...]]` target to a page path (relative, POSIX), if possible.

    - `entities/acme-corp` → `wiki/entities/acme-corp.md` if it exists.
    - `acme-corp` → any page with that slug.
    - Any exact relative path (with or without .md) matching a known page.
    - `entities/acme#section` and `entities/acme^block-id` resolve the same
      as `entities/acme` — the fragment is preserved on the WikiLink dataclass
      but doesn't affect path resolution.
    """
    page_part, _frag = _split_fragment(target)
    t = page_part.strip().lstrip("/")
    if not t:
        return None

    candidates = [t, f"{t}.md"]
    # Typical style: `entities/acme-corp` without the wiki/ prefix.
    candidates.extend([f"wiki/{t}", f"wiki/{t}.md"])

    for c in candidates:
        if c in known_paths:
            return c

    # Slug-only lookup.
    if "/" not in t and t in page_index_by_slug:
        return page_index_by_slug[t]

    return None


def extract_candidate_entities(text: str) -> list[str]:
    """Heuristically extract capitalized multi-word phrases as entity candidates."""
    multi: set[str] = set()
    single_counts: dict[str, int] = {}
    word_re = re.compile(r"[A-Z][A-Za-z0-9][A-Za-z0-9\-']*")

    # Split on sentence/line boundaries so runs of capitalized words don't
    # span punctuation.
    for sent in re.split(r"[.!?\n]+", text):
        words = sent.strip().split()
        run: list[str] = []
        for w in words:
            clean = w.strip(",;:\"'()[]")
            if word_re.fullmatch(clean):
                run.append(clean)
            else:
                if len(run) >= 2:
                    multi.add(" ".join(run))
                run = []
        if len(run) >= 2:
            multi.add(" ".join(run))

    for w in word_re.findall(text):
        single_counts[w] = single_counts.get(w, 0) + 1

    result = list(multi)
    # Add single words appearing ≥ 3 times (likely proper nouns).
    for w, c in single_counts.items():
        if c >= 3 and w not in multi:
            result.append(w)
    return result
