"""Wiki config loading — `.wiki/config.toml`."""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path

if sys.version_info >= (3, 11):
    import tomllib
else:  # pragma: no cover
    import tomli as tomllib  # type: ignore[no-redef]


@dataclass
class PathsConfig:
    raw: str = "raw"
    wiki: str = "wiki"


@dataclass
class SearchConfig:
    backend: str = "bm25"
    stopwords: str = "builtin"


@dataclass
class LintConfig:
    stale_days: int = 30
    min_link_density: int = 1


@dataclass
class ConventionsConfig:
    wikilink_style: str = "obsidian"
    citation_style: str = "footnote"
    slug_style: str = "kebab-case"


@dataclass
class ObsidianConfig:
    """Settings for the Obsidian companion-editor integration."""

    vault_name: str = ""        # empty = use the directory name
    prefer_cli: bool = True     # set false to always use the obsidian:// URI


@dataclass
class WikiConfig:
    paths: PathsConfig = field(default_factory=PathsConfig)
    search: SearchConfig = field(default_factory=SearchConfig)
    lint: LintConfig = field(default_factory=LintConfig)
    conventions: ConventionsConfig = field(default_factory=ConventionsConfig)
    obsidian: ObsidianConfig = field(default_factory=ObsidianConfig)

    @classmethod
    def load(cls, wiki_dir: Path) -> "WikiConfig":
        cfg_path = wiki_dir / ".wiki" / "config.toml"
        if not cfg_path.exists():
            return cls()
        data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
        paths = PathsConfig(**data.get("paths", {}))
        search = SearchConfig(**data.get("search", {}))
        lint = LintConfig(**data.get("lint", {}))
        conventions = ConventionsConfig(**data.get("conventions", {}))
        obsidian = ObsidianConfig(**data.get("obsidian", {}))
        return cls(
            paths=paths,
            search=search,
            lint=lint,
            conventions=conventions,
            obsidian=obsidian,
        )


DEFAULT_CONFIG_TOML = """\
[paths]
raw = "raw"
wiki = "wiki"

[search]
backend = "bm25"
stopwords = "builtin"

[lint]
stale_days = 30
min_link_density = 1

[conventions]
wikilink_style = "obsidian"
citation_style = "footnote"
slug_style = "kebab-case"

[obsidian]
vault_name = ""    # empty = use the directory name
prefer_cli = true  # set false to always use the obsidian:// URI
"""
