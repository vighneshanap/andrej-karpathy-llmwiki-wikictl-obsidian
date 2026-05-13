# wikictl documentation

Welcome. `wikictl` is a CLI + MCP server for **LLM-maintained markdown
wikis**. These docs explain the pattern, the tool, and how to use them
together.

## Start here

1. **[Getting started](getting-started.md)** — create your first wiki,
   ingest a source, ask a question. ~10 minutes end-to-end.
2. **[Concepts](concepts.md)** — the three-layer architecture (`raw/`,
   `wiki/`, `CLAUDE.md`), page types, why this pattern works.
3. **[Conventions](conventions.md)** — wikilinks, citations, slugs,
   contradictions, log entry format. The rules of the road.

## Using the tool

- **[CLI reference](cli-reference.md)** — every command, every flag, with
  worked examples.
- **[MCP integration](mcp-integration.md)** — technical reference: tool
  schemas, transport, `--tool-prefix`, troubleshooting. (For per-tool
  setup, see the **Second brain** section below.)
- **[Workflows](workflows.md)** — the ingest / query / lint loops in depth.

## Learn from examples

- **[Scenarios](scenarios.md)** — complete walkthroughs for concrete use
  cases (team knowledge base, research wiki, book companion, competitive
  intelligence).
- **[Examples](examples.md)** — real page examples for every type, with
  annotations.

## Second brain — multi-tool setup

- **[Second brain overview](second-brain.md)** — how it works, tool
  comparison table, the two-path model (read + write), quick-start per tool.
- **[Vault patterns](vault-patterns.md)** — per-project, centralised, or
  hybrid? Directory structures, `WIKI_DIR` setup, decision flowchart.

### Per-tool setup guides

- **[Claude Code](setup-claude-code.md)** — native, fully automatic, no
  extra configuration beyond MCP server entry. Optional slash commands
  available — see [slash-commands.md](slash-commands.md).
- **[Cursor](setup-cursor.md)** — MCP native, fully automatic, rules file
  in `.cursor/rules/`. All three vault patterns covered.
- **[GitHub Copilot + VS Code](setup-copilot.md)** — instruction layer +
  VS Code tasks + keyboard shortcuts. One keystroke per session.
- **[Antigravity](setup-antigravity.md)** — MCP mode (automatic) or
  instruction mode (manual capture). Both covered.
- **[Slash commands](slash-commands.md)** — `/wiki-ingest`, `/wiki-ask`,
  `/wiki-capture`, … — discoverable shortcuts for the common Claude Code
  workflows.

### Common questions

- **[FAQ](faq.md)** — do I need to run the MCP server? do I need the
  Claude API? can tools do it automatically? vault size, troubleshooting.

## Companion editors

- **[Obsidian integration](obsidian-integration.md)** — how the vault
  works in Obsidian (it's compatible by default), the new `wikictl open`,
  `obsidian-status`, `init --obsidian`, and `capture --reveal`
  commands, plus the dual-tool model for AI agents.

## For product/platform teams

- **[Production playbook](production-playbook.md)** — using LLMWiki as a
  RAG replacement in a multi-tenant product: architecture, storage,
  ingestion pipelines, APIs, observability, security, economics, and a
  staged rollout plan.

## Quick links

- [Install & quickstart](../README.md#install)
- [The LLM Wiki pattern (background)](../../llm-wiki.md)
- [Design notes](../README.md#design-notes)

## When you're stuck

1. `wikictl status` tells you what the tool thinks your wiki looks like.
2. `wikictl lint` surfaces everything that's inconsistent.
3. `wikictl reindex` rebuilds the cache if you suspect drift.
4. Delete `.wiki/cache.db` and re-run any command — it will regenerate.
5. The wiki is just markdown files in a git repo. `git log` and
   `git diff` are your friends.
