# GitHub Copilot + VS Code setup guide

Copilot doesn't support MCP (as of mid-2026), so it can't call `wiki_capture`
directly. The integration uses two channels instead:

1. **Instruction layer** — `.github/copilot-instructions.md` tells Copilot
   the wiki exists, how to search it, and what JSON to produce at session end.
2. **Command layer** — VS Code tasks + keyboard shortcuts let you capture a
   session in about 20 seconds.

**Capture effort:** one keyboard shortcut at end of session.

---

## Prerequisites

- VS Code with GitHub Copilot extension
- `wikictl` installed: `pip install -e C:/path/to/wikictl`
- A wiki vault: `wikictl init C:/Users/you/brain` or `wikictl init .`

---

## Step 1 — Create your vault

```bash
# Centralised brain (recommended for individuals)
wikictl init C:/Users/you/brain

# Per-project
cd C:/projects/my-app
wikictl init .

# Set WIKI_DIR so CLI works from anywhere without --wiki-dir
# PowerShell $PROFILE:
$env:WIKI_DIR = "C:/Users/you/brain"
```

---

## Step 2 — Add Copilot instructions

Copy the template and edit it for your project:

```bash
mkdir -p .github
cp wikictl/integrations/vscode-copilot/copilot-instructions.md \
   .github/copilot-instructions.md
```

Open the file and fill in:
- Your stack (language, frameworks, DB)
- Your domain (what the project does)
- The path to your wiki vault

**Example filled-in header:**

```markdown
## About this project

- **Stack:** TypeScript + Next.js + PostgreSQL + Redis
- **Team size:** 2 people
- **Domain:** E-commerce checkout platform
- **Wiki vault:** C:/Users/you/brain
```

Copilot reads `.github/copilot-instructions.md` automatically in every
chat session for that workspace. No other config needed.

---

## Step 3 — Add VS Code tasks

```bash
mkdir -p .vscode
cp wikictl/integrations/vscode-copilot/tasks.json .vscode/tasks.json
```

If you already have a `tasks.json`, merge the `tasks` and `inputs` arrays
from the template into yours.

**What the tasks do:**

| Task name | What it runs |
|-----------|-------------|
| Wiki: Search | `wikictl search "<query>"` — prompts for query |
| Wiki: Status | `wikictl status` — vault health at a glance |
| Wiki: Capture session (from clipboard) | `wikictl capture` — reads JSON from stdin |
| Wiki: Capture session (from file) | `wikictl capture <path>` |
| Wiki: Lint | `wikictl lint` — checks for broken links, orphans |
| Wiki: Log last 20 entries | `wikictl log --tail 20` |
| Wiki: Log decision | `wikictl log-append decision "..."` |
| Wiki: Affected by current file | `wikictl affected <current file>` |
| Wiki: Bridge (AI-powered) | `wiki-bridge.py` — full auto from transcript |
| Wiki: Reindex | `wikictl reindex` |

---

## Step 4 — Bind keyboard shortcuts (recommended)

Open **File → Preferences → Keyboard Shortcuts** → click the JSON icon
top right → add:

```json
[
  {
    "key": "ctrl+shift+w",
    "command": "workbench.action.tasks.runTask",
    "args": "Wiki: Search"
  },
  {
    "key": "ctrl+shift+alt+w",
    "command": "workbench.action.tasks.runTask",
    "args": "Wiki: Capture session (from clipboard)"
  },
  {
    "key": "ctrl+shift+l",
    "command": "workbench.action.tasks.runTask",
    "args": "Wiki: Lint"
  },
  {
    "key": "ctrl+shift+d",
    "command": "workbench.action.tasks.runTask",
    "args": "Wiki: Log decision"
  }
]
```

---

## Daily workflow

### Session start — search the wiki

**Option A — ask Copilot:**
> "Check the wiki for anything relevant to adding rate limiting."

Copilot will respond with a shell command block:
```bash
python -m wikictl search "rate limiting API Redis" --limit 5
```
Run it in the terminal. Read the output. Tell Copilot what was found.

**Option B — keyboard shortcut:**
Press **Ctrl+Shift+W** → type your search query → results appear in terminal.
Paste the relevant bits into the Copilot chat as context.

---

### During session — log decisions

When you and Copilot agree on a non-obvious choice:

**Option A — ask Copilot to generate the command:**
> "Log this to the wiki: we chose Redis sorted sets for rate limiting
> because they give O(log N) operations and natural TTL."

Copilot produces:
```bash
python -m wikictl log-append decision \
  "Use Redis sorted sets for rate limiting" \
  --body "O(log N) ops, natural TTL, 100 req/min per user"
```
Copy, run in terminal. Done.

**Option B — keyboard shortcut:**
Press **Ctrl+Shift+D** → type the decision title → type the rationale.

---

### Session end — capture to vault

This is the one manual step. It takes about 20 seconds.

**Step 1 — ask Copilot in chat:**
> "This session is done. Generate the wiki capture JSON so I can save it
> to my second brain."

Copilot produces JSON following the format in `copilot-instructions.md`:

```json
{
  "session_summary": "Implemented Redis-based rate limiting on the API",
  "tool": "copilot",
  "log_kind": "capture",
  "pages": [
    {
      "type": "decision",
      "title": "Use Redis sorted sets for rate limiting",
      "slug": "use-redis-sorted-sets-rate-limiting",
      "content": "## Decision\n\nWe use Redis sorted sets...\n\n## Rationale\n\nO(log N) operations...\n\n## Configuration\n\n100 req/min per user, 60s window TTL.",
      "tags": ["redis", "rate-limiting", "api"],
      "merge": false
    },
    {
      "type": "concept",
      "title": "API rate limiting",
      "slug": "api-rate-limiting",
      "content": "## Summary\n\nAll public API endpoints enforce rate limits...",
      "merge": true
    }
  ]
}
```

**Step 2 — press Ctrl+Shift+Alt+W** (Wiki: Capture task)

A terminal opens. The task runs `python -m wikictl capture` which reads
from stdin.

**Step 3 — paste the JSON, press Ctrl+D** (Linux/Mac) or **Ctrl+Z + Enter** (Windows)

Output:
```
Created: wiki/concepts/decisions/use-redis-sorted-sets-rate-limiting.md
Updated: wiki/concepts/api-rate-limiting.md
[2026-05-12 10:14] capture | Implemented Redis-based rate limiting on the API
```

Total time: ~20 seconds. Vault updated.

---

## Alternative: fully automatic via wiki-bridge.py

If you want zero-manual-steps and are OK spending ~$0.01 per session on
the Claude API:

**Step 1 — set your API key:**
```powershell
$env:ANTHROPIC_API_KEY = "sk-ant-..."
```

**Step 2 — after any session, copy the entire Copilot chat transcript**
(select all in the chat panel → Ctrl+C)

**Step 3 — run the bridge task:**
Press **Ctrl+Shift+P** → `Tasks: Run Task` → `Wiki: Bridge (AI-powered capture from transcript)`

Or from terminal:
```bash
# Pipe clipboard directly (Windows PowerShell):
Get-Clipboard | python integrations/universal/wiki-bridge.py --tool copilot

# macOS:
pbpaste | python integrations/universal/wiki-bridge.py --tool copilot
```

The bridge sends the transcript to Claude, extracts all decisions/concepts/
entities, and calls `wikictl capture` for you. No JSON writing required.

---

## Example: three sessions, one week

### Monday — rate limiting session

*You ask:* "Help me add rate limiting to the API."

*Copilot chat produces (at end):*
```json
{
  "session_summary": "Added Redis rate limiting",
  "tool": "copilot",
  "pages": [
    { "type": "decision", "title": "Use Redis sorted sets for rate limiting", ... },
    { "type": "entity",   "title": "Rate limiter middleware",              ... }
  ]
}
```

*You press Ctrl+Shift+Alt+W, paste, Ctrl+D.*
→ 2 pages written.

---

### Wednesday — auth session

*You ask:* "Check the wiki for anything on auth, then help me add MFA."

*Copilot runs search — finds:* `auth-architecture.md` (from a previous session)
→ Already knows your auth stack. No re-explanation needed.

*At end, captures:*
```json
{
  "pages": [
    { "type": "decision", "title": "Use TOTP for MFA", ... },
    { "type": "concept",  "title": "Auth architecture",
      "merge": true, "content": "## MFA layer (added 2026-05-14)\n\n..." }
  ]
}
```

→ New decision page + auth-architecture.md updated with new section.

---

### Friday — new colleague joins

*Colleague opens Copilot chat:*
> "What do I need to know to work on the auth service?"

*Copilot runs:* `wikictl search "auth service"` → returns `auth-architecture.md`,
`use-rs256-for-jwt.md`, `use-totp-for-mfa.md`

Colleague gets a full briefing from the vault in seconds. No one had to write a README.

---

## Vault structure after one week

```
wiki/
  concepts/decisions/
    use-redis-sorted-sets-rate-limiting.md  ← Monday
    use-rs256-for-jwt.md                    ← Tuesday
    use-totp-for-mfa.md                     ← Wednesday
  concepts/
    api-rate-limiting.md                    ← Monday (updated Wed)
    auth-architecture.md                    ← existing (updated Wed + Thu)
  entities/
    rate-limiter-middleware.md              ← Monday
    auth-service.md                         ← Tuesday
  analyses/
    mobile-token-refresh-edge-case.md       ← Thursday
  log.md:
    [2026-05-12] capture | Redis rate limiting
    [2026-05-13] decision | Use RS256 for JWT
    [2026-05-14] capture | TOTP MFA added
    [2026-05-15] capture | Mobile auth edge cases documented
```

---

## Troubleshooting

### Copilot ignores the wiki in chat

- Check `.github/copilot-instructions.md` exists with content
- The file must be in `.github/` at the repo root (not `.github/copilot/`)
- Try opening a new chat window — Copilot reads instructions per-window

### `python -m wikictl` not found

- Run from the virtualenv where wikictl is installed
- Or use the full path: `C:/path/to/venv/Scripts/python.exe -m wikictl`
- Add the venv to VS Code's integrated terminal (`terminal.integrated.env.*`)

### Task hangs waiting for input (Ctrl+D doesn't work)

- On Windows: `Ctrl+Z` then `Enter` closes stdin in the integrated terminal
- Or save JSON to a file and use `Wiki: Capture session (from file)` instead

### JSON parse error when capturing

- Most common cause: unescaped newlines in content field
- Use `\n` for newlines in JSON strings, not actual newlines
- Copilot sometimes wraps strings incorrectly — fix with find/replace

### Wiki search finds nothing

- Run `wikictl status` to check page count
- Run `wikictl reindex` if cache seems stale
- Check `WIKI_DIR` points to the right vault

---

## Optional: open captured pages in Obsidian

If you have Obsidian installed and the official Obsidian CLI enabled
(Obsidian Settings → General → "Command line interface"), append
`--reveal` to your capture command so the page is brought to focus
right after the write:

```bash
wikictl capture --reveal "$(cat .wiki/session-spec.json)"
```

Or update your VS Code task:

```json
{
  "label": "Wiki: Capture (and reveal in Obsidian)",
  "command": "python -m wikictl capture --reveal \"${input:captureSpec}\""
}
```

Silent no-op when Obsidian isn't running, so it's safe to leave on
permanently. See [obsidian-integration.md](obsidian-integration.md) for
the new `wikictl open`, `obsidian-status`, and `init --obsidian`
commands.
