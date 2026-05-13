# Design notes

The principles and trade-offs behind `wikictl`'s shape. Useful if you're
hacking on the codebase or wondering "why isn't there a … here?".

## No embeddings in v1

BM25 only. Simple, deterministic, no network, no model server. Embeddings
are tempting but they're a heavy dependency, they go stale when you swap
models, and they make the tool stop working offline. BM25 covers the
common case (find pages that mention these terms) and the wiki's
hand-curated link graph covers the rest (related pages by association).

If embeddings ever land, they'll be a swap-in `[search] backend = "vector"`
config option, not a default — so the offline path stays first-class.

## No LLM calls inside `wikictl`

`wikictl` itself is deterministic. It never calls a model. The agent is
the other half (Claude Code, Cursor, Copilot, Antigravity, …); `wikictl`
is the bookkeeping primitive that the agent calls.

This is on purpose:

- `wikictl` works offline, in CI, and inside corporate environments
  where outbound API calls are blocked.
- It runs on your laptop with no API key.
- It's testable — every operation produces a structured, reproducible
  result.
- The cost model is "free + electricity"; agent calls are billable
  separately.

The optional `integrations/universal/wiki-bridge.py` script *does* call
the Anthropic API, but it lives outside `wikictl` proper, requires
`ANTHROPIC_API_KEY`, and is opt-in.

## Cache invalidation by mtime

`.wiki/cache.db` is a SQLite file that mirrors the filesystem state.
Each page row stores its mtime; on every operation, `wikictl` checks
which files changed since the last index and re-parses just those.

Per-file invalidation is fast — sub-second for normal use. A full
`wikictl reindex` is also fast (O(seconds) for 1000 pages) so the
fallback for "I don't trust the cache" is cheap.

The cache is safe to delete at any time. It rebuilds on the next
command.

## Lint is heuristic, not authoritative

`wikictl lint` flags issues like `uncited` (a claim-shaped sentence
without a nearby `[^src:slug]` citation) and `stale` (an entity page
older than a referenced source). Both are heuristics — false positives
are expected. Treat the report as **hints to triage**, not as a
required clean state.

## Raw sources are tracked, not always searchable

Drop-anything into `raw/`: PDFs, HTML, transcripts, spreadsheets, code.
`wikictl` registers each file in the cache so `wikictl status` can show
"5 raw files, 3 ingested, 2 pending" — but it only **text-searches**
markdown files via `--include-raw`. Other formats are placeholders
until an agent ingests them or you convert them.

The conversion path of least resistance:

- PDFs: Obsidian Web Clipper, `pdftotext`, `pandoc`, `marker`
- HTML: Obsidian Web Clipper, `readability` extractors, `pandoc`
- Office docs: `pandoc`, `docling`, manual export

Once converted to markdown, they ingest like any other source.

## Wikilinks over markdown links

Pages link each other with `[[target|alias]]`, not with markdown
`[alias](path)`. Reasons:

- Obsidian-compatible by default
- Resilient to file moves (slug stays the same; path can change)
- Visually distinct from external links in source markdown
- Easier to extract and index reliably

External links use plain markdown. Source citations use a footnote
form `[^src:slug]` so they can be styled separately and counted by lint.

## SQLite for the link graph

`.wiki/cache.db` is one file, no server, no extra dependency. SQLite
handles the read load (BM25 query, backlinks, neighbourhood walks)
trivially even at 10k+ pages. Concurrent reads are safe; rare
concurrent writes from multiple sessions are protected by SQLite's own
locking and ultimately by git history if anything goes wrong.

We are unlikely to need anything heavier than SQLite for the personal
or small-team use cases this tool targets. If you do, the storage
layer is cleanly behind `Graph` in `src/wikictl/graph.py`.

## CLI and MCP from one source of truth

Every operation is a method on `Wiki` (`src/wikictl/wiki.py`). Both the
CLI (`cli.py`) and the MCP server (`mcp_server.py`) are thin wrappers
around those methods. This means:

- Adding a new operation is one method + two thin wrappers + tests
- The CLI and MCP surfaces never drift in semantics
- Tests run against the `Wiki` class directly without subprocess overhead

Keep this discipline when adding new commands.

## Bundled vs packaged data

The `templates/` (CLAUDE.md + page templates) and `integrations/`
directories are packaged into the wheel via hatchling's `force-include`,
so `pip install wikictl` ships them and the `install-integration`
command can copy them into a project. In editable installs, both
locations are read directly from the repo.

`importlib.resources` handles both cases.

## Why no plugin for Obsidian / VS Code / etc.

Obsidian already provides search, graph view, and backlinks — wikictl's
features that overlap with those (BM25 search, link graph) would be
duplicate UI for marginal value. The wikictl-specific features (lint,
affected pages, capture) are better surfaced through the CLI and AI
tools than through a TypeScript plugin we'd need to maintain in
parallel.

If a plugin ever lands, it'll likely be a thin wrapper that calls the
MCP server — not a re-implementation in TS.

## Versioning

Pre-1.0. The CLI surface is reasonably stable (the operations have
existed in roughly this form for a while), but flag names and output
shapes can change in any 0.x release. The 1.0 cut will lock the CLI
and MCP tool schemas; until then, pin a version if you script against
specific behaviour.
