# Cursor — LLMWiki second brain integration

Cursor supports MCP natively, which means wikictl wires in **identically** to
how it works in Claude Code. Cursor reads `.mdc` rule files the same way
Claude Code reads `CLAUDE.md`. The result: every Cursor session automatically
maintains your wiki.

## Which setup to use?

| You want... | Use |
|-------------|-----|
| Per-project wikis (isolated) | `wiki-brain.mdc` + single MCP entry (no `--wiki-dir`) |
| One central vault for everything | `wiki-brain.mdc` + single MCP entry with `--wiki-dir ~/brain` |
| Both (recommended) | `wiki-brain-hybrid.mdc` + two MCP entries |

## Setup (5 minutes)

### 1. Copy the rules file

Copy `wiki-brain.mdc` into your project's Cursor rules directory:

```
your-project/
  .cursor/
    rules/
      wiki-brain.mdc    ← copy here
```

Or use the Cursor UI: **Settings → Rules → Add rule from file**.

### 2. Add wikictl as an MCP server in Cursor

Open Cursor **Settings → MCP** and add one of:

**Option A — per-project (auto-detects `.wiki/` in each repo):**
```json
{
  "mcpServers": {
    "wiki-project": {
      "command": "python",
      "args": ["-m", "wikictl", "serve-mcp"]
    }
  }
}
```

**Option B — centralised brain (one vault for all projects):**
```json
{
  "mcpServers": {
    "wiki": {
      "command": "python",
      "args": ["-m", "wikictl", "serve-mcp",
               "--wiki-dir", "C:/Users/you/brain"]
    }
  }
}
```

**Option C — hybrid (both, recommended):**
```json
{
  "mcpServers": {
    "wiki": {
      "command": "python",
      "args": ["-m", "wikictl", "serve-mcp",
               "--wiki-dir", "C:/Users/you/brain"]
    },
    "wiki-project": {
      "command": "python",
      "args": ["-m", "wikictl", "serve-mcp",
               "--tool-prefix", "project_"]
    }
  }
}
```

The `--tool-prefix project_` namespaces the second server's tools so they
don't collide with the brain's. You'll get two distinct toolsets:
`wiki_*` (brain) and `project_wiki_*` (project).

Use `wiki-brain-hybrid.mdc` for Option C so Cursor knows when to write to each.

**Windows note:** use forward slashes or escaped backslashes in paths.

**Verify:** In a Cursor chat, type `What wiki tools do you have?` — Cursor
should list `wiki_search`, `wiki_capture`, etc.

### 3. That's it

Open any project in Cursor. The `wiki-brain.mdc` rule fires on every session.
Cursor will:

1. Call `wiki_search` before starting work (looks up what's already known)
2. Call `wiki_log_append` when a decision is made
3. Call `wiki_capture` at the end of the session (creates/updates pages)
4. Call `wiki_lint` to check health

## What Cursor auto-creates in your wiki

After a typical session you'll find:

```
wiki/
  concepts/decisions/
    use-zod-for-validation.md     ← decision made today
  concepts/
    error-handling-strategy.md    ← concept clarified today (merged with existing)
  entities/
    payment-gateway.md            ← new entity discovered
```

And in `wiki/log.md`:
```
## [2026-05-08 14:32] capture | Refactored auth middleware to use RS256
- tool: cursor
- pages: wiki/concepts/decisions/use-rs256-for-jwt.md, wiki/entities/auth-service.md
```

## Customising the rules

Edit `wiki-brain.mdc` for your workflow. Common tweaks:

```markdown
---
description: Wiki brain
globs: ["src/**/*.ts", "src/**/*.py"]   # only fire on source files
alwaysApply: false                       # only when file matches glob
---
```

Or add project-specific page types, directories, or naming conventions.

## Troubleshooting

| Symptom | Fix |
|---------|-----|
| "No wiki tools available" | Check MCP config path and restart Cursor |
| "WikiNotFoundError" | The `--wiki-dir` path in MCP config doesn't have `.wiki/` |
| Pages written to wrong directory | Check `type` field in your capture spec |
| Cursor doesn't call wiki tools | Ensure `alwaysApply: true` in the `.mdc` file |
