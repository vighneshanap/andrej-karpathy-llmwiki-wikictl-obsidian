# Frequently asked questions

Real questions from real usage — organised by topic.

---

## The MCP server

### Do I need to run the MCP server somewhere before I start working?

**No. Never. You don't start it.**

The MCP server is a stdio subprocess — not a daemon, not a service, not
a background process. Claude Code and Cursor spawn it automatically when
a session opens, and kill it when the session closes.

```
You open Cursor
  → Cursor reads MCP config
  → Cursor spawns: python -m wikictl serve-mcp --wiki-dir C:/brain
  → That process lives only while the session is active
  → You close Cursor → process dies
```

No ports. No Docker. No "is it up?" checks. Nothing to manage.

### How does Cursor know where the MCP server is?

You configure it once in Cursor's MCP settings (or `~/.cursor/mcp.json`).
After that, Cursor handles everything. See [setup-cursor.md](setup-cursor.md).

### Does the server keep state between sessions?

No. Each session spawns a fresh process. State lives in the vault (markdown
files) and the cache (`.wiki/cache.db`), not in the server process.

### What if I open multiple Cursor windows at once?

Each window spawns its own server process. They all read/write the same
vault on disk. The SQLite cache handles concurrent reads safely. Concurrent
writes from multiple sessions are rare in practice — if they happen, git
history gives you a safety net.

---

## Claude API and automation

### Do I need the Claude API (Anthropic API) to use this?

**No.** The Claude API is only used by `wiki-bridge.py`, which is an
optional utility for tools that can't call wikictl directly.

```
Claude Code   → wikictl via MCP  → NO Claude API needed
Cursor        → wikictl via MCP  → NO Claude API needed
Antigravity   → wikictl via MCP  → NO Claude API needed (if MCP-capable)
Copilot       → you run CLI      → NO Claude API needed
              → wiki-bridge.py   → YES, needs ANTHROPIC_API_KEY (optional)
```

The AI tool's own intelligence (Cursor's AI, Claude Code's Claude) generates
the capture JSON and calls `wiki_capture`. `wikictl` itself never calls any
AI API.

### Can these tools do it automatically without me writing any JSON or running any commands?

**Cursor, Claude Code, Antigravity with MCP: fully automatic — zero effort.**

The rules file (`wiki-brain.mdc` / `CLAUDE.md`) instructs the agent to:
1. Search wiki before starting
2. Log decisions mid-session
3. Capture pages at end of session
4. Lint the vault

The agent generates the JSON itself and calls `wiki_capture` via MCP.
You never see or touch the JSON.

**Copilot: one keystroke at end of session.**

Copilot doesn't support MCP. You ask it to generate the capture JSON,
then press one keyboard shortcut to write it. ~20 seconds total.

**Any tool with wiki-bridge.py: fully automatic if you have `ANTHROPIC_API_KEY`.**

Save or pipe the session transcript → `wiki-bridge.py` sends it to Claude
for extraction → calls `wikictl capture`. But this uses the API.

### How much does wiki-bridge.py cost?

Very little. It uses `claude-3-5-haiku` by default (cheapest model).
A typical 10-minute session transcript is ~1-3k tokens → under $0.01 per
session. You can set `WIKI_BRIDGE_MODEL=claude-sonnet-4-5` for better
extraction on complex sessions.

---

## Vault location and structure

### Should each project have its own wiki, or one wiki for everything?

Both work. Three patterns:

| Pattern | Setup | Best for |
|---------|-------|----------|
| Per-project | `.wiki/` in each repo | Teams, isolated projects |
| Centralised | One `~/brain` vault, set `WIKI_DIR` | Personal second brain |
| Hybrid | Both, two MCP entries | Individuals on multiple projects |

See [vault-patterns.md](vault-patterns.md) for full detail, directory structures,
and a decision flowchart.

### How do I make all tools point to my home wiki without setting --wiki-dir everywhere?

Set `WIKI_DIR` in your shell profile once:

```powershell
# PowerShell $PROFILE:
$env:WIKI_DIR = "C:/Users/you/brain"
```

```bash
# .bashrc / .zshrc:
export WIKI_DIR="$HOME/brain"
```

Every `wikictl` command and MCP server invocation (that doesn't override
with `--wiki-dir`) will use that path.

### Can two projects share one wiki?

Yes — just point both at the same vault. In the hybrid pattern, you run
`wikictl serve-mcp --wiki-dir ~/brain` for both projects. Project-specific
pages can live in `wiki/projects/<project-name>.md` as overview pages that
link into the shared knowledge graph.

### How big will the vault get?

A year of daily usage across a few projects: 200-600 pages typical.
BM25 search stays fast well past 10,000 pages. The SQLite cache at 600
pages is under 1 MB. The markdown files themselves are tiny.

---

## How often to run wikictl manually

### Do I have to run anything before I start working?

**No** — for MCP-capable tools (Claude Code, Cursor, Antigravity with MCP).
The agent calls `wiki_search` automatically before starting because the
rules file tells it to.

**Rarely** — for Copilot. You might press one keyboard shortcut to search
before starting, or just ask Copilot to run it. Not mandatory.

### Is there anything I should run regularly?

```bash
# After any session where you suspect cache drift:
wikictl reindex

# Weekly: check for orphaned pages (nothing links to them):
wikictl orphans

# After bulk-editing pages manually:
wikictl lint

# To see what was done recently:
wikictl log --tail 20
```

That's it. The agent handles lint after every session automatically for
MCP tools.

---

## What gets captured and what doesn't

### What should go in the wiki?

**Yes:**
- Decisions and their rationale (the *why*, not just the *what*)
- Domain concepts and how they apply to your project specifically
- Entity relationships — what service calls what, who owns what
- Gotchas, failure modes, limitations discovered
- Open questions and investigations
- Source summaries (PDFs, specs you've ingested)

**No:**
- Implementation details better suited to code comments
- Temporary debugging output
- Things that will change within 24 hours
- Secrets, credentials, PII
- Generic documentation (language docs, framework docs)

### What if the agent writes something incorrect?

The wiki is a git repo. Your safety net:

```bash
git diff           # see what changed
git revert HEAD    # undo the last commit
git log --oneline  # find the commit to revert to
```

Run `wikictl lint` after any suspicious session. Tell Claude/Cursor
explicitly: "The last session wrote an incorrect page — please review and
correct `wiki/concepts/decisions/that-page.md`."

### What if the same concept gets written twice (duplicate pages)?

Run `wikictl lint` — it reports orphans and duplicate-ish slugs. You can
also ask the agent: "Search for 'rate limiting' and merge any duplicates."

The agent will find both pages, combine the content, update links, and
delete the redundant one.

---

## Selective context injection (read path)

### Why not just load the entire wiki into every session?

Because at 300 pages × 200 lines = 60,000 lines, you'd fill the context
window with noise. The whole point is loading 3-8 *relevant* pages, not
all pages.

The vault's value comes from the search + link graph, not from dumping
everything. A good `wiki_search` returns the 5 most relevant pages for
the current task. That's surgical context — no noise.

### How does the agent decide which pages to load?

1. `wiki_search("<task description>")` — BM25 ranking across all pages
2. `wiki_backlinks(<page>)` — everything that links to a relevant page
3. `wiki_affected(<file>)` — when opening a file, what wiki pages discuss it
4. `wiki_graph(<page>)` — the local neighborhood around a key concept

The rules file instructs the agent to do all of this at session start.

---

## Troubleshooting

### wikictl commands fail with "no .wiki/ found"

Either:
- You're not in or above a project that has been initialised
- `WIKI_DIR` is set to a path without `.wiki/`

Fix:
```bash
# Check where it's looking:
echo $env:WIKI_DIR         # PowerShell
echo $WIKI_DIR             # bash

# Create the vault:
wikictl init <path>

# Or re-run from inside an initialised project:
cd C:/projects/my-app
wikictl status
```

### Cache seems wrong (search returns stale results)

```bash
wikictl reindex
```

Rebuilds the SQLite cache from scratch by re-reading all markdown files.
Takes a few seconds even for large vaults.

### How do I move the vault to a new location?

```bash
# 1. Move the directory
mv C:/old/brain C:/new/brain

# 2. Update WIKI_DIR
$env:WIKI_DIR = "C:/new/brain"

# 3. Update MCP config --wiki-dir paths

# 4. Reindex (path references in cache need updating)
cd C:/new/brain
wikictl reindex
```

### Agent stopped updating the wiki

Most common causes:
1. `CLAUDE.md` or `.mdc` rules file was deleted or modified — restore from
   `integrations/cursor/wiki-brain.mdc` or `wikictl`'s template
2. MCP config changed — restart the AI tool
3. The vault path changed — update `--wiki-dir` in MCP config

---

## Obsidian

### Do I need Obsidian to use wikictl?

**No.** wikictl is a complete tool on its own — CLI + MCP server +
markdown files in a git repo. Obsidian is an optional graphical
front-end that makes browsing, editing, and visualising the wiki nicer.
Pick it up when you want; nothing in wikictl assumes it's there.

### Does the Obsidian app need to be running for wikictl to work?

**No.** wikictl works fine when Obsidian is closed (or not installed).
The only features that need Obsidian running are:

- `wikictl capture --reveal` — focuses the new page in the open app
- `wiki_open` MCP tool — same idea
- `obsidian-status` reporting `app_running: yes`

When Obsidian isn't running, all of the above are silent no-ops or
fall back to the `obsidian://` URI scheme (which auto-launches the
app). wikictl never errors because Obsidian is closed.

### What's the difference between `wiki_search` and `obsidian search`?

| | `wiki_search` (wikictl) | `obsidian search` (Obsidian CLI) |
|--|------|------|
| Requires Obsidian running | no | yes |
| Algorithm | BM25 with custom tokenizer + stopwords | Obsidian's own indexer |
| Includes `raw/` sources | yes (with `--include-raw`) | no |
| Surfaces in user's UI | no | yes (highlights matches in the open app) |
| Works in CI / scripts | yes | no |

Use `wiki_search` for agent-driven retrieval (default). Use
`obsidian search` when you specifically want results to show up in the
user's open Obsidian window.

### Can I use Obsidian Sync / iCloud / Dropbox to sync the vault?

Yes, but **be careful with `.wiki/cache.db`**:

- Obsidian Sync respects the `.wiki/` ignore filter set by
  `init --obsidian`, so it won't sync the SQLite cache by default.
- For iCloud / Dropbox / Google Drive, exclude `.wiki/cache.db`
  manually — concurrent syncs of a SQLite file can corrupt it.
- The wiki itself (`wiki/`, `raw/`) syncs fine. Each machine rebuilds
  its own cache on first wikictl invocation.

### Will Obsidian and wikictl fight over the same file?

Practically no. wikictl writes pages atomically and only when you (or
an agent) invoke a command. Obsidian writes when you save in the editor.
There's no live two-way watcher to race with the editor. If you do see
a conflict (rare), `git diff` is your truth-source — the vault is a
git repo.
