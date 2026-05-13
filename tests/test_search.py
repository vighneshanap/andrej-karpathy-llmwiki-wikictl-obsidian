from __future__ import annotations

from pathlib import Path

from wikictl.wiki import Wiki


def test_search_finds_acme(sample_wiki: Path) -> None:
    wiki = Wiki(sample_wiki)
    wiki.reindex()
    hits = wiki.search("Acme revenue growth")
    assert hits
    top = hits[0]
    assert "acme" in top.path.lower()


def test_search_type_filter(sample_wiki: Path) -> None:
    wiki = Wiki(sample_wiki)
    wiki.reindex()
    hits = wiki.search("pricing", type_filter="concept")
    assert hits
    assert all(h.type == "concept" for h in hits)


def test_affected_picks_up_known_entities(sample_wiki: Path) -> None:
    wiki = Wiki(sample_wiki)
    wiki.reindex()
    raw = sample_wiki / "raw" / "acme-q3-2026-transcript.md"
    hits = wiki.affected(raw, limit=10)
    paths = [h.path for h in hits]
    assert "wiki/entities/acme-corp.md" in paths
