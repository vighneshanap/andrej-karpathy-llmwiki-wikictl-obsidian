# MCP integration — technical reference

This page is the **technical reference** for the MCP server: what tools it
exposes, what their schemas look like, how the transport works, and how
to operate multiple servers in the same client.

> **Looking for setup steps?** See the per-tool guides:
> [setup-claude-code.md](setup-claude-code.md), [setup-cursor.md](setup-cursor.md),
> [setup-copilot.md](setup-copilot.md), [setup-antigravity.md](setup-antigravity.md).
> This page assumes you already know which tool you're wiring up and need
> the underlying details.

## What MCP is

**Model Context Protocol** is an open protocol for connecting LLM agents
to tools and data sources. An MCP server is just a process that speaks
the protocol over stdin/stdout (the "stdio transport").

Claude Code, Cursor, and other MCP-capable tools are MCP *clients* — they
spawn MCP servers as child processes, talk to them, and surface their
tools to the model.

## Transport — stdio, on demand

`wikictl serve-mcp` speaks stdio MCP. The flow:

```
Client opens session
  → Reads MCP config
  → Spawns: python -m wikictl serve-mcp [...args]
  → Connects to its stdin/stdout
  → Negotiates capabilities, lists tools
  → Tool calls are JSON-RPC messages over stdio
Client closes session
  → Sends shutdown
  → Subprocess exits
```

There is no port, no daemon, no Docker container. The MCP server is a
short-lived subprocess. You don't run it manually.

## Tools exposed

| Tool | Matches CLI command |
|------|--------------------|
| `wiki_status` | `wikictl status` |
| `wiki_index` | `wikictl index` |
| `wiki_search` | `wikictl search` |
| `wiki_affected` | `wikictl affected` |
| `wiki_backlinks` | `wikictl backlinks` |
| `wiki_orphans` | `wikictl orphans` |
| `wiki_graph` | `wikictl graph` |
| `wiki_contradictions` | `wikictl contradictions` |
| `wiki_uncited` | `wikictl uncited` |
| `wiki_log` | `wikictl log` |
| `wiki_log_append` | `wikictl log-append` |
| `wiki_capture` | `wikictl capture` |
| `wiki_lint` | `wikictl lint` |
| `wiki_reindex` | `wikictl reindex` |
| `wiki_init` | `wikictl init` |
| `wiki_open` | `wikictl open` |
| `wiki_obsidian_status` | `wikictl obsidian-status` |

Each tool returns JSON-friendly dicts (dataclasses serialised, paths as
strings). The client surfaces them as native tools to the model.

## Tool schemas — full parameter list

### `wiki_status(wiki_dir?)`
Returns: `{ wiki_dir, page_counts, source_count, raw_total, raw_ingested,
raw_pending, last_ingest, orphan_count, contradiction_count, stale_count }`

### `wiki_search(query, type?, limit=10, include_raw=false, wiki_dir?)`
Returns: `[ { path, title, type, score, snippet }, ... ]`

### `wiki_affected(source_path, limit=20, wiki_dir?)`
Returns: `[ { path, title, type, score, reason }, ... ]`

### `wiki_backlinks(page, wiki_dir?)`
Returns: `[ { source_path, line, target_raw }, ... ]`

### `wiki_orphans(wiki_dir?)`
Returns: `[ { path, type, title, slug, ... }, ... ]`

### `wiki_graph(page, depth=1, wiki_dir?)`
Returns: `{ "<path>": { path, title, type, outbound[], inbound[] }, ... }`

### `wiki_contradictions(wiki_dir?)`
Returns: `[ { path, line, text, context }, ... ]`

### `wiki_uncited(wiki_dir?)`
Returns: `[ { path, line, sentence }, ... ]`

### `wiki_log(tail?, since?, grep?, wiki_dir?)`
Returns: `[ { timestamp, kind, title, body, pages[] }, ... ]`

### `wiki_log_append(kind, title, pages?, body?, wiki_dir?)`
Returns: the appended entry as a dict.

### `wiki_capture(spec_json, reveal=false, wiki_dir?)`
`spec_json` is a JSON string with `session_summary`, `tool`, `pages[]`, etc.
Returns: `{ pages_written[], pages_updated[], log_entry, errors[], revealed? }`.

`reveal` (default `false`): if `true`, after capture the first
newly-written page is focused in the running Obsidian app via the
official Obsidian CLI. Silent no-op if the CLI isn't installed or the
app isn't running. Adds `revealed: bool` to the return value.

Full spec format: see [`cli-reference.md#capture`](cli-reference.md).

### `wiki_open(page?, vault?, uri_only=false, dry_run=false, wiki_dir?)`
Open the vault (or a specific page) in Obsidian.

- `page`: page path or slug. `None` opens the vault root.
- `vault`: override the vault name (default: directory name or
  `[obsidian] vault_name` from config).
- `uri_only`: force the `obsidian://` URI scheme even if the official
  CLI is available.
- `dry_run`: return what would happen without launching.

Returns: `{ method: "cli" | "uri", target, launched, error?, page }`.

### `wiki_obsidian_status(wiki_dir?)`
Reports the Obsidian environment as seen by wikictl.

Returns: `{ cli_available, cli_path?, app_running, vault_name,
sample_uri, notes[] }`.

Useful for an agent to decide whether to try
`wiki_capture(reveal=true)` or to suggest the user install / launch
Obsidian.

### `wiki_lint(wiki_dir?)`
Returns: `{ summary: { kind: count, ... }, issues: [ ... ] }`

### `wiki_reindex(wiki_dir?)`
Returns: `{ pages, links, raw_sources }` (counts).

### `wiki_init(path)`
Returns: `{ wiki_dir }`. Note: only `path` parameter, no `wiki_dir`.

## `--wiki-dir` resolution rules

Each tool call resolves the wiki vault in this order:

1. The `wiki_dir` argument passed in the tool call (if non-null).
2. The `--wiki-dir` flag the server was started with (if any).
3. The `WIKI_DIR` environment variable (if set).
4. Walk up from the server process's cwd looking for `.wiki/`.

For predictable behaviour, prefer (2) — start the server with an explicit
`--wiki-dir`. The walk-up fallback (4) depends on what cwd the client uses
to spawn the subprocess, which can vary.

## `--tool-prefix` — running multiple servers in one client

If you register two MCP servers with default names, both expose tools
named `wiki_search`, `wiki_capture`, etc. — and the client cannot
distinguish them.

Solution: pass `--tool-prefix <prefix>` to namespace the tools.

```bash
# Server 1 (no prefix): exposes wiki_search, wiki_capture, ...
wikictl serve-mcp --wiki-dir ~/brain

# Server 2 (prefix=project_): exposes project_wiki_search, project_wiki_capture, ...
wikictl serve-mcp --tool-prefix project_
```

This is how the [hybrid vault pattern](vault-patterns.md#pattern-3--hybrid-recommended)
keeps brain and project tools separate.

## MCP config locations

Config locations vary by client. Common spots:

| Client | Config file |
|--------|------------|
| Claude Code (CLI) | `~/.claude/settings.json` (global) or `.claude/settings.json` (project) |
| Claude Desktop | macOS: `~/Library/Application Support/Claude/claude_desktop_config.json`<br>Windows: `%APPDATA%\Claude\claude_desktop_config.json` |
| Cursor | Cursor Settings → MCP, or `~/.cursor/mcp.json` |
| Project-level (any client) | `.mcp.json` at the repo root |

Run `claude mcp --help` for the authoritative location for your install.

## Minimal config — single server

```json
{
  "mcpServers": {
    "wikictl": {
      "command": "python",
      "args": ["-m", "wikictl", "serve-mcp",
               "--wiki-dir", "C:/absolute/path/to/wiki"]
    }
  }
}
```

> Use **absolute paths** in `--wiki-dir`. Relative paths break when the
> client spawns the server from a different cwd than yours.

> On Windows, prefer `python -m wikictl` over `wikictl` directly — it
> avoids PATH and `.exe` shim issues.

## Two-server config — hybrid pattern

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

The brain server's tools: `wiki_search`, `wiki_capture`, …
The project server's tools: `project_wiki_search`, `project_wiki_capture`, …

Some clients additionally prefix tool names with the server name (e.g.
Claude Code may show `mcp__wiki__wiki_search`). The `--tool-prefix` is
applied *before* any client-side prefix and is what guarantees uniqueness
inside the server itself.

## CLI fallback (no MCP)

If a client lacks MCP support (or you prefer not to set it up), agents
can still drive `wikictl` via shell. The `CLAUDE.md` and integration
instruction files document the equivalent CLI commands. Claude Code,
Cursor, and other tools will shell out via their `Bash` / terminal tool.

The capture spec for `wiki_capture` is identical to what `wikictl capture`
takes via stdin / file argument, so the same workflow works in both modes.

## Troubleshooting

### Client doesn't see the tools
- Did you restart the client after editing config?
- Is the config JSON valid? Most clients silently ignore broken config.
- Is `python -m wikictl serve-mcp` runnable from the cwd the client uses?
  Try absolute paths everywhere.
- Check the client's MCP logs.

### `WikiNotFoundError` from tool calls
- `--wiki-dir` is wrong, or that path has no `.wiki/` subdirectory
- Resolution order ran out of candidates — set `--wiki-dir` explicitly
- Run `wikictl status --wiki-dir <path>` from a terminal to confirm

### Tool calls time out
- `wiki_reindex` on a very large vault (10k+ pages) can take >30s
- Increase the client's tool timeout
- Otherwise, all operations should return in well under 1s

### Output is garbled / contains ANSI color codes
- That's from the CLI's `rich` output, which shouldn't appear in MCP
  responses. If it does, the server is misconfigured — file a bug.
- MCP output is structured JSON, not formatted text.

### Two servers, tools collide
- The default tool names are the same. Pass `--tool-prefix` to one of
  them to namespace its tools. See above.

## See also

- [setup-claude-code.md](setup-claude-code.md) — Claude Code setup walkthrough
- [setup-cursor.md](setup-cursor.md) — Cursor setup walkthrough
- [vault-patterns.md](vault-patterns.md) — when to use `--tool-prefix` (hybrid)
- [cli-reference.md](cli-reference.md) — full CLI flags including `serve-mcp`
- [workflows.md](workflows.md) — what an agent does with these tools
