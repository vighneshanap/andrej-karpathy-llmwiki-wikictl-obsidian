# wikictl

[![CI](https://github.com/vighneshanap/wikictl/actions/workflows/ci.yml/badge.svg)](https://github.com/vighneshanap/wikictl/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13-blue.svg)](pyproject.toml)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)

> An LLM-maintained markdown wiki — your **second brain across Cursor,
> Copilot, Claude Code, and Antigravity**. Editable in **Obsidian**.
> No vector DB. No embeddings. No lock-in.

`wikictl` is the tooling half of the **LLM Wiki** pattern: instead of
RAG-over-PDFs, an agent **incrementally builds and maintains** a
persistent, hand-curated knowledge base. The vault is plain markdown
in a git repo. The agent does the bookkeeping. You curate the sources
and ask the questions.

> **The pattern is from
> [Andrej Karpathy's "LLM Wiki" gist](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f).**
> All credit for the idea goes to him. This repo is just a sharp,
> deterministic CLI + MCP server for the bookkeeping primitives that
> pattern needs.
>
> > "Instead of RAG-style retrieval over raw documents, the agent
> > **incrementally builds and maintains** a persistent markdown wiki
> > as sources arrive. The wiki is a compounding artifact — the agent
> > does the bookkeeping, the human curates sources and asks questions."
> > — Andrej Karpathy

## Why wikictl

- **Replaces RAG-over-PDFs** with a persistent, agent-curated knowledge base
- **Plain markdown in git** — no embeddings, no vector DB, no lock-in
- **CLI and MCP server from one source of truth** — your agents call it natively
- **BM25 search** — fast, deterministic, offline, no model server
- **Editable in Obsidian** out of the box — bidirectional, lossless,
  fragment-preserving wikilinks
- **Compounds across all your AI tools** — one vault, four agents,
  shared knowledge

## What it's great at

1. **Replacing RAG** for personal and small-team knowledge bases.
2. **Being a second brain** across AI coding tools — every session
   reads what every prior session figured out.
3. **Working with Obsidian** as a graphical front-end — both can write,
   neither breaks the other.

## Tool support

| Tool | MCP | Auto-capture | Effort per session |
|------|-----|-------------|-------------------|
| **Claude Code** | native | fully automatic | none |
| **Cursor** | native | fully automatic | none |
| **Antigravity** | when supported | fully automatic | none |
| **GitHub Copilot** | not yet | one keystroke | ~20 sec |
| **Any other tool** | — | via `wiki-bridge.py` | ~0 sec + API key |

**The MCP server isn't a daemon.** Tools spawn it as a stdio
subprocess automatically. You never run it manually.
**No Claude API needed** for MCP-capable tools — only the optional
`wiki-bridge.py` calls Anthropic.

→ Per-tool guides: [Claude Code](docs/setup-claude-code.md) ·
[Cursor](docs/setup-cursor.md) · [Copilot](docs/setup-copilot.md) ·
[Antigravity](docs/setup-antigravity.md)

## Quickstart (60 seconds)

```bash
# 1. Install
uv pip install -e .                  # or: pip install -e .

# 2. Create your second brain (with Obsidian-friendly defaults)
wikictl init ~/brain --obsidian

# 3. Wire your tools (Claude Code gets 8 slash commands: /wiki-ingest, /wiki-ask, …)
wikictl install-integration cursor
wikictl install-integration copilot
wikictl install-integration claude-code

# 4. Point WIKI_DIR at your brain so every tool finds it
export WIKI_DIR="$HOME/brain"        # bash / zsh
$env:WIKI_DIR = "$HOME/brain"        # PowerShell

# 5. Open the vault in Obsidian (optional)
wikictl open
```

That's it. Your agents now read from and write to a shared markdown
vault. Obsidian opens it as-is — same files, same wikilinks.

## Install

`wikictl` is **not yet on PyPI**. Install from source.

### With uv (recommended)

```bash
git clone https://github.com/vighneshanap/wikictl
cd wikictl
uv sync --all-extras                 # editable + all dev deps + lockfile
uv run wikictl --help                # verify
```

Once published to PyPI, `uv tool install wikictl` will be the one-liner.

### With pip

```bash
git clone https://github.com/vighneshanap/wikictl
cd wikictl
pip install -e '.[dev]'
wikictl --help
```

Requires **Python 3.11+**.

### Windows note

`pip install` drops the script into `%APPDATA%\Python\PythonXXX\Scripts\`,
which is often not on `PATH`, and the `.exe` shim may be blocked on
corporate machines. Use `python -m wikictl` as a drop-in replacement
for every command in this README:

```powershell
python -m wikictl init C:\Users\me\brain --obsidian
python -m wikictl --help
```

## Vault patterns — where does the wiki live?

| Pattern | Setup | Best for |
|---------|-------|----------|
| **Per-project** | `.wiki/` in each repo (auto-detected) | Teams, isolated projects |
| **Centralised brain** | One `~/brain` vault, `WIKI_DIR` set once | Personal second brain |
| **Hybrid** | Both, two MCP entries with `--tool-prefix` | Individuals across many projects |

→ Full guide: [docs/vault-patterns.md](docs/vault-patterns.md)

## How it works

**Read path** — when an agent answers a question:
```
task signal → wiki_search → 3-8 relevant pages injected as context
```

**Write path** — when an agent finishes a session:
```
session summary → wiki_capture → pages written, log appended, lint run
```

**Multi-tool** — the vault is on disk, not behind an API. Cursor writes
it on Monday; Claude Code reads it on Tuesday; Obsidian shows it on
Wednesday. No sync, no central server.

→ Architecture in depth: [docs/concepts.md](docs/concepts.md)

## Wiki layout

```
my-brain/
├── CLAUDE.md             # bundled agent instructions
├── .wiki/                # tooling state (cache, config, templates)
├── .obsidian/            # optional, written by `init --obsidian`
├── raw/                  # source documents — immutable, you own these
└── wiki/                 # agent-owned, structured pages
    ├── index.md
    ├── log.md            # append-only session/decision log
    ├── overview.md
    ├── entities/         # services, teams, products, customers
    ├── concepts/         # patterns, ideas, architecture
    │   └── decisions/    # ADRs
    ├── sources/          # one summary per raw/ file
    └── analyses/         # query-derived pages worth keeping
```

## Command reference (short)

| Command | Purpose |
|---------|---------|
| `wikictl init <path> [--obsidian]` | Scaffold a new wiki (optionally with Obsidian config) |
| `wikictl status` | Page counts, orphans, contradictions, stale pages |
| `wikictl search <query>` | BM25 search (`--type`, `--limit`, `--include-raw`) |
| `wikictl capture <spec> [--reveal]` | Persist an AI session as wiki pages |
| `wikictl affected <raw-path>` | Pages likely affected by this new source |
| `wikictl backlinks <page>` | Pages that link here |
| `wikictl orphans` | Pages with zero inbound links |
| `wikictl graph <page> [-n N]` | Local link neighborhood, N hops |
| `wikictl contradictions` / `wikictl uncited` | Lint slices |
| `wikictl log [--tail/--since/--grep]` / `wikictl log-append <kind> <title>` | Read or append the session log |
| `wikictl lint` | All health checks |
| `wikictl index` / `wikictl reindex` / `wikictl watch` | Index regeneration |
| `wikictl open [page]` | Open vault / page in Obsidian (CLI → URI fallback) |
| `wikictl obsidian-status` | Diagnostic for Obsidian integration |
| `wikictl doctor` | Comprehensive setup check — Python, vault, MCP, Obsidian, integrations |
| `wikictl serve-mcp [--tool-prefix PREFIX]` | Start the MCP server over stdio |
| `wikictl mcp-config <client> [--pattern hybrid]` | Print ready-to-paste MCP config for cursor / claude-code / claude-desktop / antigravity |
| `wikictl install-integration <tool\|all>` | Copy integration files (cursor / copilot / antigravity / claude-code) into a project |

Full reference: [docs/cli-reference.md](docs/cli-reference.md).

## Documentation

**Getting started**
- [getting-started.md](docs/getting-started.md) — your first wiki in 10 minutes
- [concepts.md](docs/concepts.md) — three-layer architecture, page types
- [conventions.md](docs/conventions.md) — wikilinks, citations, slugs, log format
- [cli-reference.md](docs/cli-reference.md) — every command with examples

**Second brain — multi-tool setup**
- [second-brain.md](docs/second-brain.md) — overview, tool comparison
- [vault-patterns.md](docs/vault-patterns.md) — per-project vs centralised vs hybrid
- [setup-claude-code.md](docs/setup-claude-code.md), [setup-cursor.md](docs/setup-cursor.md),
  [setup-copilot.md](docs/setup-copilot.md), [setup-antigravity.md](docs/setup-antigravity.md)
- [slash-commands.md](docs/slash-commands.md) — `/wiki-ingest`, `/wiki-ask`, `/wiki-capture`, … for Claude Code
- [obsidian-integration.md](docs/obsidian-integration.md) — Obsidian as graphical front-end
- [faq.md](docs/faq.md) — MCP server, Claude API, automation, troubleshooting

**Advanced**
- [workflows.md](docs/workflows.md) — ingest / query / lint loops
- [scenarios.md](docs/scenarios.md) — team wiki, research, book notes, competitive intel
- [examples.md](docs/examples.md) — real page examples (entity, concept, ADR, …)
- [mcp-integration.md](docs/mcp-integration.md) — MCP technical reference (tool schemas, transport)
- [production-playbook.md](docs/production-playbook.md) — multi-tenant RAG replacement
- [design-notes.md](docs/design-notes.md) — why wikictl is shaped the way it is

## Contributing

Contributions are welcome — bugs, features, docs, tests, all of it. See
[CONTRIBUTING.md](CONTRIBUTING.md) for the dev environment, test setup,
and PR checklist. Be excellent: see [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).

If `wikictl` is useful to you, **please star the repo**. It's the most
direct way to let me know the pattern is landing for someone other
than me, and it helps people find this when they're searching for "RAG
alternatives" or "Obsidian + AI agents".

Security issues: see [SECURITY.md](SECURITY.md) — please don't file
public bugs for those.

## Credits

- **[Andrej Karpathy](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f)**
  for the original LLM Wiki idea. This whole project is just a faithful
  Python implementation of the bookkeeping side of his pattern.
- **[Anthropic](https://www.anthropic.com)** for Claude Code and the
  [Model Context Protocol](https://modelcontextprotocol.io) — the
  agent-tool runtime this is designed around.
- **[Obsidian](https://obsidian.md)** for being the perfect graphical
  companion to a markdown vault, and for shipping the
  [official CLI](https://obsidian.md/cli) that makes round-trip
  integration clean.
- Everyone who's filed an issue, sent a PR, or shared a vault
  layout — `wikictl` gets sharper with every contribution.

## License

MIT — see [LICENSE](LICENSE).

---

**Stable enough to use, not yet 1.0.** The CLI surface is settled but
flag names and output shapes can change in 0.x releases. Pin a version
if you're scripting against specific behaviour. See
[CHANGELOG.md](CHANGELOG.md) for the full release history.
