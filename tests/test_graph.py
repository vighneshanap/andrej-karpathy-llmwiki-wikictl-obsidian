from __future__ import annotations

from pathlib import Path

from wikictl.wiki import Wiki


def test_reindex_and_backlinks(sample_wiki: Path) -> None:
    wiki = Wiki(sample_wiki)
    wiki.reindex()

    acme_backlinks = wiki.backlinks("wiki/entities/acme-corp.md")
    assert len(acme_backlinks) >= 3  # overview, pricing-strategy, our-company, analyses, index
    sources = {row["source_path"] for row in acme_backlinks}
    assert "wiki/overview.md" in sources
    assert "wiki/concepts/pricing-strategy.md" in sources
    assert "wiki/entities/our-company.md" in sources


def test_orphans_excludes_index_log_overview(sample_wiki: Path) -> None:
    wiki = Wiki(sample_wiki)
    wiki.reindex()
    orphans = {p.path for p in wiki.orphans()}
    assert "wiki/entities/orphan-widget.md" in orphans
    # log and overview may or may not be linked-to; the orphan check excludes
    # those types from the report regardless.
    assert not any(o.endswith("log.md") for o in orphans)


def test_graph_returns_neighborhood(sample_wiki: Path) -> None:
    wiki = Wiki(sample_wiki)
    wiki.reindex()
    nodes = wiki.neighborhood("entities/acme-corp", depth=1)
    assert "wiki/entities/acme-corp.md" in nodes
    node = nodes["wiki/entities/acme-corp.md"]
    assert len(node.outbound) >= 1  # links to pricing-strategy & our-company
