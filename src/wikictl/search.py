"""BM25 search over wiki page bodies."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable

from rank_bm25 import BM25Okapi

from wikictl.graph import Graph, PageRow

# Small built-in English stopword list. Kept short; users who need a richer
# list can tune this later.
STOPWORDS: frozenset[str] = frozenset(
    """
    a an and are as at be but by for from has have he her him his i if in
    into is it its me my no not of on or our she that the their them then
    there these they this to us was we were what when which who will with
    would you your
    """.split()
)

_TOKEN_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_\-']*")


def tokenize(text: str) -> list[str]:
    return [
        t.lower()
        for t in _TOKEN_RE.findall(text)
        if len(t) > 1 and t.lower() not in STOPWORDS
    ]


@dataclass
class SearchHit:
    path: str
    score: float
    snippet: str
    type: str | None
    title: str


class Search:
    """BM25 search over a set of PageRow objects."""

    def __init__(self, pages: list[PageRow]) -> None:
        self.pages = pages
        self._tokenized: list[list[str]] = [
            tokenize(f"{p.title}\n{p.body}") for p in pages
        ]
        non_empty = [t if t else ["_"] for t in self._tokenized]
        self._bm25 = BM25Okapi(non_empty) if non_empty else None

    @classmethod
    def from_graph(
        cls,
        graph: Graph,
        include_raw: bool = False,
        raw_dir: str | None = None,
    ) -> "Search":
        pages = graph.all_pages()
        if include_raw and raw_dir is not None:
            # Also include raw markdown sources, with body set to file text.
            for row in graph.raw_sources():
                path = str(row["path"])
                if not path.endswith(".md") and not path.endswith(".txt"):
                    continue
                try:
                    text = (graph.wiki_dir / path).read_text(encoding="utf-8")
                except Exception:
                    continue
                pages.append(
                    PageRow(
                        path=path, type="raw", title=path,
                        slug=path, created=None, updated=None,
                        sources=[], tags=[], body=text, mtime=0.0,
                    )
                )
            self = cls(pages)
            return self
        return cls(pages)

    def query(
        self,
        q: str,
        *,
        limit: int = 10,
        type_filter: str | None = None,
    ) -> list[SearchHit]:
        if self._bm25 is None or not self.pages:
            return []
        tokens = tokenize(q)
        if not tokens:
            return []
        scores = self._bm25.get_scores(tokens)
        hits: list[SearchHit] = []
        for page, score in zip(self.pages, scores):
            if type_filter and page.type != type_filter:
                continue
            if score <= 0:
                continue
            hits.append(
                SearchHit(
                    path=page.path,
                    score=float(score),
                    snippet=_snippet(page.body, tokens),
                    type=page.type,
                    title=page.title,
                )
            )
        hits.sort(key=lambda h: h.score, reverse=True)
        return hits[:limit]


def _snippet(body: str, tokens: Iterable[str], width: int = 160) -> str:
    """Return a short excerpt around the first matching token."""
    if not body:
        return ""
    lowered = body.lower()
    for t in tokens:
        idx = lowered.find(t)
        if idx >= 0:
            start = max(0, idx - width // 2)
            end = min(len(body), idx + width // 2)
            prefix = "…" if start > 0 else ""
            suffix = "…" if end < len(body) else ""
            excerpt = body[start:end].replace("\n", " ").strip()
            return f"{prefix}{excerpt}{suffix}"
    return body[:width].replace("\n", " ").strip() + ("…" if len(body) > width else "")
