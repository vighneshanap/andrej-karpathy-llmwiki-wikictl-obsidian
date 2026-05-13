# Claude Code — wikictl integration

This directory ships **slash commands** for Claude Code that wrap the
common wiki workflows. Slash commands are discoverable (auto-complete
in Claude Code's input box), self-documenting, and faster to invoke
than the natural-language equivalents.

The natural-language path keeps working — slash commands are a
shortcut, not a replacement.

## Bundle contents

```
.claude/commands/
├── wiki-ingest.md       /wiki-ingest <raw-file>     Full ingest workflow
├── wiki-ask.md          /wiki-ask <question>        Search + answer with citations
├── wiki-status.md       /wiki-status                Vault health summary
├── wiki-lint.md         /wiki-lint                  Walk through lint issues
├── wiki-capture.md      /wiki-capture [summary]     Persist this session as wiki pages
├── wiki-affected.md     /wiki-affected <raw-file>   Recon — pages affected by a source
├── wiki-open.md         /wiki-open [page]           Open page/vault in Obsidian
└── wiki-graph.md        /wiki-graph <page> [depth]  Link neighborhood
```

## Install

```bash
# In your project root:
wikictl install-integration claude-code

# Or specify a target:
wikictl install-integration claude-code --target /path/to/project
```

Files land at `.claude/commands/*.md`. Claude Code picks them up
automatically — no restart needed.

> **Project-level vs user-level.** Files at `.claude/commands/` are
> only available in that project's Claude Code sessions. To make them
> global, copy them to `~/.claude/commands/` instead. The
> `install-integration claude-code` command always installs at the
> project level by default; pass `--target ~` to install globally.

## Daily workflow

A typical session with slash commands:

```
/wiki-status                           # quick pulse-check
/wiki-affected raw/new-spec.md         # recon before ingesting
/wiki-ingest raw/new-spec.md           # actually ingest
/wiki-ask what changed in the auth flow
/wiki-capture                          # at session end
/wiki-open auth-architecture           # browse the result in Obsidian
/wiki-lint                             # health-check before closing
```

The same operations are still available as natural language:

```
"ingest raw/new-spec.md"
"what changed in the auth flow"
"capture this session to the wiki"
```

Use whichever feels right at the moment. Slash commands are great when
you know exactly what you want; natural language is great when the
question is fuzzier.

## Prerequisites

- Claude Code installed and configured with the wikictl MCP server
  (see [docs/setup-claude-code.md](../../docs/setup-claude-code.md))
- A wiki vault initialised with `wikictl init` (optionally
  `--obsidian` for clean defaults)
- The bundled `CLAUDE.md` in the vault — slash commands assume Claude
  Code has read it

## Customising the commands

Each command is a plain markdown file with a frontmatter block. Edit
freely. Common customisations:

- **Add project-specific defaults** — e.g. always pass a `type` filter
  to `/wiki-ask` for a particular project
- **Change the priority order** in `/wiki-lint` if your project has
  different concerns
- **Tighten or relax the capture criteria** in `/wiki-capture`

Files are read on each invocation; no rebuild step required.

## Why slash commands matter

The wiki pattern works without them — Claude Code can do everything
through natural language and `CLAUDE.md`. But slash commands change
the feel:

- **Discoverable**: typing `/` shows the menu of available commands
- **Self-documenting**: `description` and `argument-hint` show in autocomplete
- **Consistent**: the same command produces the same workflow every time
- **Composable**: shorter to chain in a single prompt
  (`/wiki-affected ... and if the recon looks good, /wiki-ingest ...`)

Once you've used them for a week, the natural-language path starts to
feel like extra friction for routine operations.
