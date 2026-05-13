# CLI reference

Every command, every flag, with a worked example.

All commands take `--wiki-dir PATH` / `-d PATH`. If omitted, `wikictl`
walks up from the current directory looking for a `.wiki/` folder.

## `init`

Scaffold a new wiki.

```bash
wikictl init <path>
wikictl init ~/my-wiki
wikictl init /tmp/demo --no-git       # skip `git init`
wikictl init ~/brain --obsidian       # also scaffold .obsidian/ config
```

Creates the directory layout, writes `CLAUDE.md`, seeds `index.md`,
`log.md`, `overview.md`, and initializes a git repo.

With `--obsidian`, also writes a minimal `.obsidian/` config so the
vault opens cleanly in Obsidian — hides `.wiki/` and `raw/assets/` from
the file explorer, sets the attachment folder to `raw/assets/`, sets
new-note default to `wiki/`, and pre-enables sensible core plugins
(graph, backlinks, search, templates, …). Adds
`.obsidian/workspace.json` (machine-local UI state) to `.gitignore`.

See [obsidian-integration.md](obsidian-integration.md) for the rest.

## `status`

High-level wiki stats.

```bash
wikictl status
```

Output:

```
Wiki: /Users/me/my-wiki
+---------------------+-----+
| pages (entity)      | 12  |
| pages (concept)     |  8  |
| pages (source)      | 14  |
| sources             | 14  |
| raw files (total)   | 15  |
| raw ingested        | 14  |
| raw pending         |  1  |
| orphans             |  2  |
| contradictions      |  1  |
| stale               |  0  |
| last ingest         | 2026-04-16 14:30 |
+---------------------+-----+
```

## `index`

Regenerate `wiki/index.md` from the current contents of `wiki/`.

```bash
wikictl index
```

Idempotent. Safe to run after any bulk change. Do not edit the generated
file by hand — it will be overwritten.

## `search`

BM25 search over wiki page bodies.

```bash
wikictl search "Acme pricing"
wikictl search "discount" --type=concept
wikictl search "migration" --limit=5
wikictl search "revenue"  --include-raw        # include raw sources too
```

Flags:

- `--type` — restrict to a single page type (`entity`, `concept`,
  `source`, `analysis`).
- `--limit N` — cap results (default 10).
- `--include-raw` — also search text files under `raw/` (markdown/txt).

## `affected`

Given a new raw source, return wiki pages likely to need updates.

```bash
wikictl affected raw/acme-q3-2026.md
wikictl affected raw/acme-q3-2026.md --limit=5
```

Combines BM25 (is the source textually similar to existing pages?) with
entity-slug exact matching (does the source mention a named thing we
already have a page for?). Each hit has a `reason` explaining why.

The typical workflow: the agent calls this **before** writing anything,
to know what needs updating.

## `backlinks`

Pages that link to a given page.

```bash
wikictl backlinks entities/acme-corp
wikictl backlinks wiki/entities/acme-corp.md     # same thing
wikictl backlinks acme-corp                      # slug lookup
```

Output: source path, line number, and the raw `[[...]]` text.

## `orphans`

Pages with zero inbound links. Index/log/overview pages are excluded.

```bash
wikictl orphans
```

Orphans aren't always bad — new pages start orphaned. Useful for finding
pages that should probably be cross-referenced from somewhere.

## `graph`

Local link neighborhood of a page.

```bash
wikictl graph entities/acme-corp
wikictl graph entities/acme-corp --depth=2
wikictl graph acme-corp -n 3
```

CLI prints an ASCII tree; MCP returns JSON.

## `contradictions`

List every `<!-- CONTRADICTION -->` marker in the wiki.

```bash
wikictl contradictions
```

Output includes the file, line, marker text, and a few lines of context
around it.

## `uncited`

Claim-like sentences that lack a nearby citation.

```bash
wikictl uncited
```

Heuristic: sentences ≥ 20 chars with a number/proper-noun/strong-word
and no `[^src:...]` within ±5 lines. **False positives expected**; treat
as hints.

## `log`

Read `wiki/log.md` entries.

```bash
wikictl log
wikictl log --tail=5
wikictl log --since=2026-04-01
wikictl log --grep=ingest
wikictl log --grep=acme --tail=10
```

Flags:

- `--tail N` — last N entries.
- `--since DATE` — entries on/after this date (`YYYY-MM-DD` or
  `YYYY-MM-DD HH:MM`).
- `--grep PATTERN` — case-insensitive regex over kind, title, body.

## `log-append`

Append a structured entry to `log.md`.

```bash
wikictl log-append ingest "Acme Q3 Earnings Call" \
    --pages=entities/acme-corp,sources/acme-q3-2026

wikictl log-append lint "Weekly lint pass" \
    --body="Resolved 3 broken links, deferred 2 contradictions."
```

The agent calls this after every operation that touches pages. You can
also call it by hand to mark events ("offsite retreat 2026-Q2",
"renamed Acme Corp → Acme Inc").

## `capture`

Persist an AI session's outputs as wiki pages. Used by AI tools (Claude Code,
Cursor, Copilot, Antigravity) to write decisions, concepts, and entities
into the vault at the end of a session.

```bash
# Inline (single-line JSON):
wikictl capture '{"session_summary":"...","tool":"cursor","pages":[...]}'

# From a file:
wikictl capture .wiki/session-spec.json

# From stdin (paste then Ctrl+D / Ctrl+Z):
wikictl capture

# After capture, focus the new page in Obsidian (if CLI installed and app running):
wikictl capture --reveal '...'
```

### `--reveal`

After a successful capture, focus the first newly-written page in
Obsidian via the official Obsidian CLI. Silent no-op if the CLI isn't
installed or the app isn't running — safe to leave on permanently.

The MCP equivalent is `wiki_capture(spec_json=..., reveal=True)`.

### Spec format

```json
{
  "session_summary": "one sentence describing what was accomplished",
  "tool": "cursor | copilot | antigravity | claude-code",
  "log_kind": "capture",
  "log_title": "optional override for the log entry title",
  "pages": [
    {
      "type": "entity | concept | decision | source | analysis",
      "title": "Human-readable title",
      "slug": "slug-format-title",
      "content": "## Section\n\nMarkdown body.",
      "tags": ["tag1", "tag2"],
      "sources": ["raw/source.pdf"],
      "path": "optional/explicit/path.md",
      "merge": true
    }
  ]
}
```

### Type-to-directory routing

| `type` | Default directory |
|--------|-------------------|
| `entity` | `wiki/entities/` |
| `concept` | `wiki/concepts/` |
| `decision` | `wiki/concepts/decisions/` |
| `source` | `wiki/sources/` |
| `analysis` | `wiki/analyses/` |

Override by passing an explicit `path` field in the page spec.

### Merge semantics

- `merge: true` (default) — if the page already exists, append the new
  content as a dated section (`<!-- captured: YYYY-MM-DD -->`) below
  existing content. Frontmatter `updated:` field is bumped.
- `merge: false` — overwrite the existing page, or create fresh.

### What it does

1. For each page in the spec: routes to the right directory, writes
   frontmatter + body, refreshes the SQLite link cache.
2. Appends a structured entry to `wiki/log.md`.
3. Returns counts of created/updated pages and any errors.

### Use from AI tools

Most AI tools call this **automatically**. Claude Code, Cursor, and
MCP-capable Antigravity invoke `wiki_capture` (the MCP tool) at session
end based on instructions in `CLAUDE.md` / `wiki-brain.mdc`. Copilot
generates the JSON spec and you trigger this command via a VS Code task.

See [second-brain.md](second-brain.md) for the full multi-tool flow.

## `open`

Open the vault, or a specific page, in Obsidian.

```bash
wikictl open                       # opens the vault root
wikictl open concepts/auth         # opens a page by path
wikictl open use-rs256-for-jwt     # opens by slug (resolved automatically)
wikictl open auth --vault brain    # override vault name
wikictl open auth --print          # print URI/command, do not launch
wikictl open auth --uri-only       # force the obsidian:// URI even if CLI present
```

### Two-tier launch strategy

1. If the official Obsidian CLI is on PATH, runs
   `obsidian read path=<resolved-path>` — the CLI focuses the page in
   the running app and auto-launches Obsidian on most platforms.
2. Otherwise, builds an `obsidian://open?vault=…&file=…` URI and
   launches via the OS handler.

`--uri-only` forces tier 2.

### Vault-name resolution

Precedence: `--vault` flag → `[obsidian] vault_name` in
`.wiki/config.toml` → vault directory name.

## `doctor`

Comprehensive setup checker. Reports Python version, wikictl install
path, vault status, MCP server health, Obsidian CLI / app status, and
which AI-tool integrations are wired up in the current directory.

```bash
wikictl doctor
wikictl doctor --target /path/to/project   # check integrations in a different dir
```

Each check is `ok`, `info`, `warn`, or `fail`. Exit code is `0` unless
any check is `fail`. Run this whenever something feels wrong — it's
the fastest way to triage setup issues.

## `mcp-config`

Print a ready-to-paste MCP config snippet for an AI tool, with paths
and platform-correct commands filled in.

```bash
wikictl mcp-config cursor                            # centralised by default
wikictl mcp-config cursor --pattern hybrid           # brain + project
wikictl mcp-config claude-code --pattern per-project # auto-detect each project
wikictl mcp-config list                              # supported clients + patterns
```

Supported clients: `claude-code`, `claude-desktop`, `cursor`, `antigravity`.
Patterns: `per-project`, `centralised` (`centralized` also accepted), `hybrid`.

The output is JSON suitable for redirecting straight into the client's
config file:

```bash
wikictl mcp-config claude-code > ~/.claude/settings.json
```

## `obsidian-status`

Diagnostic command. Reports CLI presence, app-running status, vault
name, and the URI that would be generated.

```bash
wikictl obsidian-status
wikictl obsidian-status --vault brain
```

Prints a short table plus context-sensitive hints (e.g. how to enable
the CLI in Obsidian's settings if it isn't on PATH).

See [obsidian-integration.md](obsidian-integration.md) for full detail.

## `lint`

Run every health check.

```bash
wikictl lint
```

Categories surfaced:

| Kind              | What it means                                          |
| ----------------- | ------------------------------------------------------ |
| `broken-link`     | `[[...]]` doesn't resolve to any page.                 |
| `contradiction`   | `<!-- CONTRADICTION -->` marker.                       |
| `orphan`          | Page has no inbound wikilinks.                         |
| `uncited`         | Claim-like sentence with no nearby citation.           |
| `stale`           | Entity/concept page older than a referenced source.    |
| `un-ingested`     | File under `raw/` with no corresponding source page.   |
| `missing-source`  | Frontmatter references a source that doesn't exist.    |

## `reindex`

Drop the SQLite cache and rebuild from scratch.

```bash
wikictl reindex
```

Fast — should take a few seconds for 1000 pages. Use when:

- You suspect the cache has drifted from the files.
- You bulk-edited pages outside Claude Code (e.g. in Obsidian).
- You cloned the wiki on a new machine.

## `watch`

Background filesystem watcher. Incrementally updates the cache as files
change.

```bash
wikictl watch
```

Keep it running in a terminal while you're iterating in Obsidian or VS
Code. Press Ctrl+C to stop. This is optional — `wikictl` will refresh the
cache per-file as needed on any command call.

## `install-integration`

Copy AI-tool integration files (rules, instructions, tasks, slash
commands) into a project so the corresponding tool is wired up.

```bash
wikictl install-integration list                          # see all available
wikictl install-integration cursor                        # cursor rules
wikictl install-integration cursor-hybrid                 # hybrid two-vault rules
wikictl install-integration copilot                       # copilot instructions + VS Code tasks
wikictl install-integration antigravity                   # antigravity agent instructions
wikictl install-integration claude-code                   # 8 slash commands at .claude/commands/
wikictl install-integration claude-code --target ~        # global slash commands
wikictl install-integration all                           # cursor + copilot + claude-code + antigravity
wikictl install-integration all --tools cursor,copilot    # subset
wikictl install-integration <tool> --overwrite            # replace existing files
```

### What `claude-code` installs

Eight slash commands at `.claude/commands/`:

| Command | Purpose |
|---------|---------|
| `/wiki-ingest <raw-file>` | Full ingestion workflow |
| `/wiki-affected <raw-file>` | Recon — pages affected by a source |
| `/wiki-ask <question>` | Search + answer with citations |
| `/wiki-capture [summary]` | Persist this session as wiki pages |
| `/wiki-status` | Vault health summary |
| `/wiki-lint` | Walk through lint issues by priority |
| `/wiki-open [page]` | Open page/vault in Obsidian |
| `/wiki-graph <page> [depth]` | Link neighborhood |

Pass `--target ~` to install at the user level (`~/.claude/commands/`)
so they're available in every Claude Code session, not just one
project. Full reference: [slash-commands.md](slash-commands.md).

### What `cursor` / `cursor-hybrid` installs

A single `.cursor/rules/wiki-brain.mdc` file. The `cursor-hybrid`
variant uses the two-vault rules (brain + project). Configure the MCP
server separately in Cursor → Settings → MCP. See
[setup-cursor.md](setup-cursor.md).

### What `copilot` installs

`.github/copilot-instructions.md` (the agent's standing instructions)
and `.vscode/tasks.json` (one-keystroke capture / search / lint via
the VS Code Run Task picker). See [setup-copilot.md](setup-copilot.md).

### What `antigravity` installs

A single `.antigravity/wiki-brain.md` file you paste into your
Antigravity agent's system prompt or custom-instructions field. See
[setup-antigravity.md](setup-antigravity.md).

## `serve-mcp`

Start the MCP server over stdio. Intended to be invoked by Claude Code,
not by hand.

```bash
wikictl serve-mcp --wiki-dir /absolute/path/to/my-wiki
```

See [mcp-integration.md](mcp-integration.md) for the JSON config block
that tells Claude Code to spawn this.

## Global flags & environment

Every command accepts these:

- `--wiki-dir PATH` / `-d PATH` — wiki root (overrides everything else).
- `--help` — usage for the current command.

**Environment variables:**

- `WIKI_DIR` — set this once in your shell profile to point all `wikictl`
  invocations at a centralised vault without passing `--wiki-dir`. The
  precedence is: `--wiki-dir` flag → `WIKI_DIR` env var → walk up from cwd.

```powershell
# PowerShell $PROFILE — centralised personal brain:
$env:WIKI_DIR = "C:/Users/you/brain"
```

```bash
# .bashrc / .zshrc:
export WIKI_DIR="$HOME/brain"
```

## Exit codes

- `0` — success.
- `1` — error (no wiki found, missing file, etc.). Error message goes to
  stderr.

## Scripting

Everything prints human-friendly tables by default via
[rich](https://rich.readthedocs.io/). For scripting, prefer the MCP tools
(which return JSON) or write Python against `wikictl.wiki.Wiki`:

```python
from pathlib import Path
from wikictl.wiki import Wiki

w = Wiki(Path("~/my-wiki").expanduser())
for hit in w.search("pricing", limit=5):
    print(hit.score, hit.path, hit.snippet)
```
