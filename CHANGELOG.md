# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- **Claude Code slash commands** — `wikictl install-integration claude-code`
  now ships eight discoverable slash commands at `.claude/commands/`:
  `/wiki-ingest`, `/wiki-ask`, `/wiki-status`, `/wiki-lint`,
  `/wiki-capture`, `/wiki-affected`, `/wiki-open`, `/wiki-graph`. Each is
  a markdown file that wraps the natural-language workflow from
  `CLAUDE.md` so common operations are auto-completable in Claude
  Code's input box. The natural-language path keeps working — slash
  commands are a shortcut, not a replacement. Pass `--target ~` to
  install at the user level (`~/.claude/commands/`) for global
  availability across all Claude Code sessions.
- New doc: `docs/slash-commands.md` — full reference for the eight
  commands plus customisation guidance.
- New tests: `tests/test_install.py` covering the install registry
  and end-to-end slash-command installation.
- **Obsidian integration** — first-class support for the official
  [Obsidian CLI](https://obsidian.md/cli) and the `obsidian://` URI scheme.
  - New `wikictl open [page]` command with two-tier launch strategy:
    prefers the official Obsidian CLI if available, falls back to the
    `obsidian://` URI scheme. Supports `--vault`, `--print`, `--uri-only`.
  - New `wikictl obsidian-status` command — reports CLI presence, app
    status, vault name, and the URI that would be generated.
  - New `wikictl init --obsidian` flag — scaffolds a minimal `.obsidian/`
    config (hides `.wiki/`, sets attachment folder, enables sensible
    core plugins).
  - New `wikictl capture --reveal` flag — focuses the first
    newly-written page in Obsidian after capture. Silent no-op when
    the CLI / app isn't available.
  - New `[obsidian]` section in `config.toml` with `vault_name` and
    `prefer_cli` keys.
  - New MCP tools: `wiki_open`, `wiki_obsidian_status`, plus a
    `reveal: bool` parameter on `wiki_capture`.
- **Lossless wikilink fragments** — the parser now preserves
  `#section` heading anchors and `^block-id` block references on
  `[[wikilinks]]`. Previously they were silently dropped on the
  `WikiLink` dataclass; now they round-trip on disk so links authored
  in Obsidian survive a wikictl reindex.
- **Open-source readiness** — `LICENSE` (MIT), `CONTRIBUTING.md`,
  `CODE_OF_CONDUCT.md` (Contributor Covenant 2.1 by reference),
  `SECURITY.md`, this changelog, and the `.github/` directory with
  issue templates, PR template, dependabot config, FUNDING, and a
  cross-platform CI workflow.
- **Tooling** — `.editorconfig`, `.pre-commit-config.yaml` (ruff +
  mypy).

### Changed

- `pyproject.toml` gained full PyPI metadata: keywords, classifiers,
  and project URLs pointing at the GitHub repo.
- README rewritten as a marketing-quality overview positioning wikictl
  as **LLMWiki + second brain + Obsidian integration**, with prominent
  attribution to Andrej Karpathy for the original LLM Wiki idea.
  Detailed sections moved to `docs/design-notes.md` and the existing
  per-tool setup guides.
- `docs/mcp-integration.md` updated with `wiki_open` /
  `wiki_obsidian_status` schemas and the `reveal` parameter.

### Fixed

- The wikilink resolver now correctly handles targets with `#section`
  or `^block-id` fragments — previously `[[page#section]]` parsed but
  the fragment was discarded.

## [0.1.0] - 2026-04-16

Initial pre-release.

### Added

- Core wikictl CLI: `init`, `status`, `index`, `search`, `affected`,
  `backlinks`, `orphans`, `graph`, `contradictions`, `uncited`, `log`,
  `log-append`, `lint`, `reindex`, `watch`, `serve-mcp`.
- FastMCP server exposing every operation as an MCP tool.
- BM25 search via `rank-bm25` (no embeddings, no network).
- SQLite-backed link graph with mtime-based cache invalidation.
- Bundled `CLAUDE.md` template + page templates (entity, concept,
  source, analysis, decision).
- `wikictl capture` command + `wiki_capture` MCP tool — persists an
  AI session's outputs as wiki pages.
- `WIKI_DIR` environment variable for centralised vault setup.
- `--tool-prefix` flag on `serve-mcp` for the hybrid two-vault MCP
  pattern (one server per vault, distinct tool namespaces).
- `wikictl install-integration <tool>` — copies integration files
  (Cursor rules, Copilot instructions, VS Code tasks, Antigravity
  instructions) into a project.
- Documentation suite under `docs/`: getting-started, concepts,
  conventions, cli-reference, mcp-integration, workflows, scenarios,
  examples, second-brain, vault-patterns, faq, production-playbook,
  per-tool setup guides for Claude Code, Cursor, Copilot, Antigravity.

[Unreleased]: https://github.com/vighneshanap/wikictl/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/vighneshanap/wikictl/releases/tag/v0.1.0
