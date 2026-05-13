from __future__ import annotations

from pathlib import Path

from wikictl.wiki import Wiki


def test_init_creates_structure(tmp_path: Path) -> None:
    target = tmp_path / "new-wiki"
    wiki = Wiki.init(target, git=False)
    assert (wiki.wiki_dir / ".wiki" / "config.toml").exists()
    assert (wiki.wiki_dir / "CLAUDE.md").exists()
    assert (wiki.wiki_dir / "raw").is_dir()
    assert (wiki.wiki_dir / "wiki" / "entities").is_dir()
    assert (wiki.wiki_dir / "wiki" / "index.md").exists()
    assert (wiki.wiki_dir / "wiki" / "log.md").exists()
    assert (wiki.wiki_dir / ".gitignore").read_text(encoding="utf-8").strip() == ".wiki/cache.db"
