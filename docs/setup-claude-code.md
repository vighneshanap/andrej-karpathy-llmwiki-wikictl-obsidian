# Claude Code setup guide

Claude Code is the native home of LLMWiki. When you run `wikictl init`,
the scaffolded `CLAUDE.md` already contains full wiki maintenance
instructions. The MCP server integrates the same way. **Nothing extra
required — it works out of the box.**

You can also install **slash commands** (`/wiki-ingest`, `/wiki-ask`,
`/wiki-status`, …) for faster, more discoverable invocation of the
common operations. See [Step 4](#step-4--optional-install-slash-commands)
below or the dedicated [slash-commands.md](slash-commands.md) reference.

---

## How it works

Claude Code reads `CLAUDE.md` before every session. Your `CLAUDE.md`
(copied from the wikictl template during `init`) contains:

- Instructions to `wiki_search` before starting any task
- Instructions to `wiki_log_append` when decisions are made
- Instructions to `wiki_capture` at end of every session
- Instructions to `wiki_lint` after writing pages
- Page format specifications, slug conventions, wikilink syntax

The MCP server gives Claude Code the tools to act on those instructions.
You do nothing per-session — the agent handles the full wiki loop.

---

## Setup (first time only)

### Step 1 — Install wikictl

```bash
git clone <wikictl-repo>
cd wikictl
pip install -e .
```

### Step 2 — Create your vault

```bash
# Recommended: centralised brain
wikictl init C:/Users/you/brain

# Or per-project
cd C:/projects/my-app
wikictl init .
```

### Step 3 — Add MCP server to Claude Code

Edit `~/.claude/settings.json` (global) or `.claude/settings.json`
(project-level):

```json
{
  "mcpServers": {
    "wikictl": {
      "command": "python",
      "args": ["-m", "wikictl", "serve-mcp",
               "--wiki-dir", "C:/Users/you/brain"]
    }
  }
}
```

Or use the Claude Code CLI:

```bash
claude mcp add wikictl python -- -m wikictl serve-mcp --wiki-dir C:/Users/you/brain
```

For the hybrid pattern (brain + project), use `--tool-prefix` so the two
servers expose distinct tool namespaces:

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

The brain server exposes `wiki_search`, `wiki_capture`, …
The project server exposes `project_wiki_search`, `project_wiki_capture`, ….

### Step 4 — (Optional) Install slash commands

Slash commands wrap the common workflows — `/wiki-ingest`, `/wiki-ask`,
`/wiki-status`, `/wiki-lint`, `/wiki-capture`, `/wiki-affected`,
`/wiki-open`, `/wiki-graph`. They're discoverable in Claude Code's
auto-complete, self-documenting, and faster than typing the
natural-language equivalent.

```bash
# Project-level (only this project's Claude Code sessions):
wikictl install-integration claude-code

# Global (every Claude Code session, anywhere):
wikictl install-integration claude-code --target ~
```

Files land at `.claude/commands/*.md` — Claude Code picks them up
automatically without a restart.

The natural-language path keeps working — slash commands are a
shortcut, not a replacement.

→ Full reference: [slash-commands.md](slash-commands.md).

### Step 5 — Verify

Start a Claude Code session and ask:
> "What wiki tools do you have? Run `wiki_status` and tell me what the
> vault looks like."

Claude will call `wiki_status` and describe the vault. If you just
initialised, it will show 3 seed pages and 0 sources.

If you installed slash commands in Step 4, type `/` in the input box
— you should see `wiki-status`, `wiki-ingest`, `wiki-ask`, etc. in
the menu.

---

## The MCP server — what it is and isn't

**It is not a daemon.** You don't start it. You don't keep it running.

Claude Code spawns it as a stdio subprocess when a session opens:

```
You open Claude Code
  → Claude reads CLAUDE.md
  → Claude reads MCP config → spawns: python -m wikictl serve-mcp
  → Claude calls wiki_search, wiki_capture, etc. over stdio
  → You close Claude Code → subprocess dies
```

No ports. No background processes. No "is the server running?" checks.
If you open ten Claude Code windows, ten MCP server processes exist
briefly and are destroyed when those windows close.

---

## The automatic session loop

This is what Claude Code does every session — driven entirely by
`CLAUDE.md`, no prompting from you:

```
SESSION START
  wiki_search("<task description>", limit=5)
  → reads top hits
  → already knows your prior decisions and architecture

DURING SESSION
  [when a choice is made]
  wiki_log_append(kind="decision", title="...", body="Rationale: ...")

  [when a new file is introduced or changed]
  wiki_affected("<file>", limit=10)
  → checks what wiki pages may need updating

SESSION END
  wiki_capture({
    session_summary: "...",
    tool: "claude-code",
    pages: [ ... ]            ← everything learned this session
  })

  wiki_lint()
  → fixes orphans, flags broken links, checks stale pages
```

---

## Example session

**You start Claude Code and say:**
> "Refactor the user authentication to support OAuth in addition to
> email/password."

**Claude Code (automatically):**

```
1. wiki_search("OAuth authentication user login", limit=5)
   → hits: auth-architecture.md, use-rs256-for-jwt.md, user-table.md

2. Reads all three pages.
   → Knows: you use RS256, user table has email/hashed_password columns,
     auth service runs on port 3001

3. Works with you.
   → Decides: use Auth0 as OAuth provider (avoids rolling your own)
   → Decides: store OAuth provider_id in user table (new column)
   → Discovers: current session tokens are short-lived (15 min) —
     OAuth refresh tokens need different TTL

4. wiki_log_append(
     kind="decision",
     title="Use Auth0 as OAuth provider",
     body="Avoids rolling our own OAuth. Auth0 free tier covers 7500 users."
   )

5. wiki_log_append(
     kind="decision",
     title="OAuth tokens get 7-day TTL, email tokens keep 15-min TTL",
     body="OAuth sessions are longer-lived by convention. Separate TTL logic."
   )

6. Session ends. wiki_capture():

   New pages:
   → wiki/concepts/decisions/use-auth0-for-oauth.md
   → wiki/concepts/decisions/oauth-vs-email-token-ttl.md
   → wiki/entities/auth0.md

   Updated pages:
   → wiki/concepts/auth-architecture.md  (new OAuth section)
   → wiki/entities/user-table.md         (new provider_id column documented)

7. wiki_lint()
   → auth0.md is an orphan → adds [[entities/auth0]] to auth-architecture.md
   → Clean.
```

**Your vault after this one session:**
- 3 new pages
- 2 updated pages
- 2 log entries
- 0 manual effort from you

---

## Vault patterns with Claude Code

Claude Code works with all three patterns. The MCP config determines which
vault is used.

### Pattern 1 — Per-project (auto-detect)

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

Use the standard `CLAUDE.md` (already in your project from `wikictl init`).

### Pattern 2 — Centralised brain

```json
{
  "mcpServers": {
    "wikictl": {
      "command": "python",
      "args": ["-m", "wikictl", "serve-mcp",
               "--wiki-dir", "C:/Users/you/brain"]
    }
  }
}
```

Move the `CLAUDE.md` to your brain vault or keep per-project ones that
reference the brain vault path.

### Pattern 3 — Hybrid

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

Add a section to `CLAUDE.md` explaining the two-vault pattern (same content
as `integrations/cursor/wiki-brain-hybrid.mdc`). The agent will see two
sets of tools: `wiki_*` for the brain, `project_wiki_*` for the project.

---

## Useful manual commands

Although the agent handles everything automatically, you may occasionally
want to run these yourself:

```bash
# Check vault health
wikictl lint

# Rebuild cache if something seems wrong
wikictl reindex

# See what was done recently
wikictl log --tail 20

# Search manually for a topic
wikictl search "payment retry logic" --limit 8

# Check what pages link to a given page
wikictl backlinks concepts/auth-architecture
```

---

## Troubleshooting

### MCP tools not available in session

1. Check `settings.json` syntax — invalid JSON will silently fail
2. Verify `python -m wikictl serve-mcp` runs without error in your terminal
3. For Windows: check path uses forward slashes
4. Try `claude mcp list` to see registered servers

### Agent doesn't search wiki at session start

- Open `CLAUDE.md` and check the wiki maintenance section is present
- It may have been overwritten — re-run `wikictl init .` (won't overwrite
  existing pages, only missing template files)

### `WikiNotFoundError` when agent calls a tool

- The `--wiki-dir` path has no `.wiki/` subdirectory
- Run `wikictl init <that-path>` to create it

### Agent writes pages but they seem wrong

- The vault is a git repo — `git diff` and `git revert` are your undo
- Run `wikictl lint` to check consistency after bad sessions
- Tell Claude: "The last session wrote some incorrect pages — please review
  and correct `wiki/concepts/decisions/that-page.md`"

---

## Optional: open captured pages in Obsidian

If you also have Obsidian installed and the official Obsidian CLI
enabled (Settings → General → "Command line interface"):

- Claude Code can call `wiki_capture(spec_json=..., reveal=True)` to
  focus the freshly-written page in the running Obsidian app
- Claude can also call the `wiki_open` MCP tool to launch any page on
  demand
- `wiki_obsidian_status` reports whether the CLI / app is reachable
  before trying anything

All of these silently no-op when Obsidian isn't running, so leaving
`reveal=true` on permanently is safe. See
[obsidian-integration.md](obsidian-integration.md) for the dual-tool
model — when to use `wiki_*` MCP tools vs `obsidian` shell commands
directly.
