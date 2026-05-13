from __future__ import annotations

from pathlib import Path

from wikictl.wiki import Wiki


def test_lint_catches_seeded_issues(sample_wiki: Path) -> None:
    wiki = Wiki(sample_wiki)
    wiki.reindex()
    report = wiki.lint()
    kinds = report.summary()

    assert kinds.get("contradiction", 0) >= 1
    assert kinds.get("un-ingested", 0) >= 1   # unread-globex-report-2026
    assert kinds.get("orphan", 0) >= 1        # orphan-widget


def test_contradictions_direct(sample_wiki: Path) -> None:
    wiki = Wiki(sample_wiki)
    wiki.reindex()
    rows = wiki.contradictions()
    assert rows
    assert any("acme-corp" in r["path"] for r in rows)
