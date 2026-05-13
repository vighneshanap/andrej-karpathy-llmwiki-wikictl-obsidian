"""Health checks for the wiki."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path

from wikictl.graph import Graph, PageRow
from wikictl.parser import parse_file

_SENTENCE_RE = re.compile(r"[^.!?\n]+[.!?]")
_NUM_RE = re.compile(r"\b\d[\d,.]*\b")
_PROPER_RE = re.compile(r"\b[A-Z][A-Za-z0-9\-']+(?:\s+[A-Z][A-Za-z0-9\-']+)*\b")
_STRONG_RE = re.compile(
    r"\b(always|never|all|none|every|first|only|most|least|largest|smallest)\b",
    re.IGNORECASE,
)
_CITATION_RE = re.compile(r"\[\^src:[A-Za-z0-9._\-]+\]")


@dataclass
class LintIssue:
    kind: str              # orphan|contradiction|uncited|broken-link|stale|un-ingested|missing-source
    path: str
    line: int | None = None
    message: str = ""


@dataclass
class LintReport:
    issues: list[LintIssue] = field(default_factory=list)

    def by_kind(self) -> dict[str, list[LintIssue]]:
        out: dict[str, list[LintIssue]] = {}
        for issue in self.issues:
            out.setdefault(issue.kind, []).append(issue)
        return out

    def summary(self) -> dict[str, int]:
        return {k: len(v) for k, v in self.by_kind().items()}


def run_lint(
    wiki_dir: Path,
    graph: Graph,
    *,
    stale_days: int = 30,
    exclude_orphan_types: tuple[str, ...] = ("index", "log", "overview"),
) -> LintReport:
    report = LintReport()
    pages = graph.all_pages()
    pages_by_path = {p.path: p for p in pages}

    # 1. Orphans.
    for p in graph.orphans(exclude_types=exclude_orphan_types):
        report.issues.append(
            LintIssue(
                kind="orphan",
                path=p.path,
                message=f"No inbound wikilinks to '{p.title}'.",
            )
        )

    # 2. Broken links.
    for row in graph.unresolved_links():
        report.issues.append(
            LintIssue(
                kind="broken-link",
                path=str(row["source_path"]),
                line=int(row["line"]) if row["line"] is not None else None,
                message=f"Unresolved wikilink: [[{row['target_raw']}]]",
            )
        )

    # 3. Contradictions and 4. Uncited claims (require re-parsing the file).
    for p in pages:
        abs_path = wiki_dir / p.path
        if not abs_path.exists():
            continue
        parsed = parse_file(abs_path, wiki_dir)
        for c in parsed.contradictions:
            report.issues.append(
                LintIssue(
                    kind="contradiction",
                    path=p.path,
                    line=c.line,
                    message=c.text.strip(),
                )
            )
        # Uncited claim heuristic.
        if p.type in {"entity", "concept", "analysis"}:
            for line_no, sentence in _iter_sentences(parsed.body):
                if _is_claim_like(sentence) and not _has_nearby_citation(
                    parsed.body, line_no
                ):
                    report.issues.append(
                        LintIssue(
                            kind="uncited",
                            path=p.path,
                            line=line_no,
                            message=sentence.strip()[:120],
                        )
                    )

    # 5. Stale pages.
    today = date.today()
    threshold = today - timedelta(days=stale_days)
    for p in pages:
        if p.type not in {"entity", "concept"}:
            continue
        d = _parse_date(p.updated)
        if d is None:
            continue
        if d < threshold:
            # Stale only if referenced source is newer.
            newest_source: date | None = None
            for s in p.sources:
                src_path = _find_source_page(pages_by_path, s)
                if src_path is None:
                    continue
                sd = _parse_date(pages_by_path[src_path].updated or pages_by_path[src_path].created)
                if sd and (newest_source is None or sd > newest_source):
                    newest_source = sd
            if newest_source is not None and newest_source > d:
                report.issues.append(
                    LintIssue(
                        kind="stale",
                        path=p.path,
                        message=(
                            f"Not updated since {p.updated}; source updated {newest_source}"
                        ),
                    )
                )

    # 6. Un-ingested raw sources.
    for row in graph.raw_sources():
        if not row["ingested"]:
            report.issues.append(
                LintIssue(
                    kind="un-ingested",
                    path=str(row["path"]),
                    message="Raw source has no corresponding sources/ page.",
                )
            )

    # 7. Pages referencing non-existent sources.
    raw_paths = {str(r["path"]) for r in graph.raw_sources()}
    raw_stems = {Path(p).stem for p in raw_paths}
    for p in pages:
        for s in p.sources:
            if s in raw_paths:
                continue
            if s in raw_stems:
                continue
            # Also accept slug-form referencing a `sources/<slug>.md` page.
            if f"wiki/sources/{s}.md" in pages_by_path:
                continue
            report.issues.append(
                LintIssue(
                    kind="missing-source",
                    path=p.path,
                    message=f"Referenced source not found: '{s}'",
                )
            )

    return report


def _iter_sentences(body: str):  # type: ignore[no-untyped-def]
    for m in _SENTENCE_RE.finditer(body):
        line = body.count("\n", 0, m.start()) + 1
        yield line, m.group(0)


def _is_claim_like(sentence: str) -> bool:
    s = sentence.strip()
    if len(s) < 20:
        return False
    # Skip headings, list markers, and fenced-code lines.
    if s.startswith(("#", "-", "*", ">", "|", "```")):
        return False
    has_num = bool(_NUM_RE.search(s))
    has_proper = bool(_PROPER_RE.search(s))
    has_strong = bool(_STRONG_RE.search(s))
    return has_num or has_proper or has_strong


def _has_nearby_citation(body: str, line_no: int, radius: int = 5) -> bool:
    lines = body.splitlines()
    lo = max(0, line_no - radius - 1)
    hi = min(len(lines), line_no + radius)
    chunk = "\n".join(lines[lo:hi])
    return bool(_CITATION_RE.search(chunk))


def _parse_date(value: str | None) -> date | None:
    if not value:
        return None
    for fmt in ("%Y-%m-%d", "%Y/%m/%d"):
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    return None


def _find_source_page(pages: dict[str, PageRow], slug: str) -> str | None:
    for path, p in pages.items():
        if p.type == "source" and (p.slug == slug or path.endswith(f"/{slug}.md")):
            return path
    return None
