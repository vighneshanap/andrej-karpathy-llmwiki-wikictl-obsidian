# Antigravity setup guide

Antigravity can integrate with LLMWiki in two modes depending on what it
supports in your version:

| Mode | Requirements | Capture | Manual effort |
|------|-------------|---------|---------------|
| **MCP mode** | Antigravity supports MCP | Fully automatic | Zero |
| **Instruction mode** | Any version | One keystroke / paste | ~20 seconds |

Check your Antigravity version for MCP support. If in doubt, use Instruction
mode — it works with every version and takes the same 20 seconds per session.

---

## Prerequisites

- `wikictl` installed: `pip install -e C:/path/to/wikictl`
- A wiki vault: `wikictl init C:/Users/you/brain`
- `WIKI_DIR` set: `$env:WIKI_DIR = "C:/Users/you/brain"` (optional but recommended)

---

## MCP mode — fully automatic

### Step 1 — Add the MCP server

In Antigravity's MCP settings (varies by version — look for "Tools",
"Integrations", or "MCP servers"):

**Pattern 2 — centralised brain:**
```json
{
  "name": "wiki",
  "command": "python",
  "args": ["-m", "wikictl", "serve-mcp",
           "--wiki-dir", "C:/Users/you/brain"]
}
```

**Pattern 3 — hybrid:**
```json
[
  {
    "name": "wiki",
    "command": "python",
    "args": ["-m", "wikictl", "serve-mcp",
             "--wiki-dir", "C:/Users/you/brain"]
  },
  {
    "name": "wiki-project",
    "command": "python",
    "args": ["-m", "wikictl", "serve-mcp",
             "--tool-prefix", "project_"]
  }
]
```

The first server exposes `wiki_*` tools (central brain), the second exposes
`project_wiki_*` tools (auto-detected project wiki).

### Step 2 — Add agent instructions

Copy `integrations/antigravity/instructions.md` into Antigravity's
agent instructions / system prompt field. This is the equivalent of
Cursor's `.mdc` rules file — it tells the agent when to search and
when to capture.

### Step 3 — Verify

Ask Antigravity: *"What wiki tools do you have?"*
It should list `wiki_search`, `wiki_capture`, `wiki_log_append`, etc.

### What happens automatically

From this point, Antigravity behaves identically to Cursor:

```
Session start:
  wiki_search("<task>") → reads relevant pages → answers with context

During session:
  wiki_log_append() → logs significant decisions as they happen

Session end:
  wiki_capture() → writes new pages, updates existing ones
  wiki_lint() → checks vault health
```

---

## Instruction mode — one-keystroke capture

Use this if Antigravity doesn't support MCP, or as a fallback.

### Step 1 — Add agent instructions

Paste the full contents of `integrations/antigravity/instructions.md`
into Antigravity's:
- Custom instructions field
- System prompt setting
- Agent configuration
- Or wherever Antigravity accepts persistent agent behaviour rules

Update the wiki path inside the instructions to match your vault.

### Step 2 — Add VS Code tasks (if using VS Code alongside Antigravity)

```bash
cp wikictl/integrations/vscode-copilot/tasks.json .vscode/tasks.json
```

The same tasks that work with Copilot work here. Bind shortcuts:

```json
{ "key": "ctrl+shift+alt+w",
  "command": "workbench.action.tasks.runTask",
  "args": "Wiki: Capture session (from clipboard)" }
```

### Step 3 — Session end workflow

At the end of any session, ask Antigravity:
> "Generate the wiki capture JSON for this session."

It will produce something like:

```json
{
  "session_summary": "Refactored checkout service to use async queue",
  "tool": "antigravity",
  "log_kind": "capture",
  "pages": [
    {
      "type": "decision",
      "title": "Use async queue for checkout processing",
      "slug": "use-async-queue-for-checkout",
      "content": "## Context\n\nSynchronous checkout calls were timing out...\n\n## Decision\n\nProcess checkout in background via Redis queue.\n\n## Consequences\n\nClient gets immediate 202 response, webhook on completion.",
      "tags": ["checkout", "redis", "async"],
      "merge": false
    }
  ]
}
```

**Option A — clipboard capture:**
Copy the JSON. Press **Ctrl+Shift+Alt+W** → paste → Ctrl+D.

**Option B — save to file then capture:**
```bash
# Save JSON to a temp file
python -m wikictl capture .wiki/session-capture.json
```

**Option C — inline:**
```bash
python -m wikictl capture '{"session_summary": "...", "tool": "antigravity", "pages": [...]}'
```

---

## Example session (instruction mode)

**You start a session:**
> "I need to add webhooks to the payment service."

**Antigravity (following instructions) says:**
> "Let me check what the wiki knows first. Run:
> `python -m wikictl search 'payment service webhooks' --limit 5`"

You run it. Returns: `payment-service.md`, `stripe.md`.

You paste the content. Antigravity now has full context on your payment
architecture and doesn't ask you to re-explain it.

---

**40 minutes of work. You decide:**
- Webhooks will retry 3 times with exponential backoff
- Failed webhooks go to a dead-letter queue in Redis
- Signature verification uses HMAC-SHA256

**You ask:**
> "Session done. Generate wiki capture JSON."

**Antigravity produces:**
```json
{
  "session_summary": "Added webhook system to payment service with retry + DLQ",
  "tool": "antigravity",
  "pages": [
    {
      "type": "decision",
      "title": "Use exponential backoff for webhook retries",
      "slug": "webhook-retry-exponential-backoff",
      "content": "## Decision\n\n3 retries with exponential backoff...\n\n## Rationale\n\nReduces thundering herd on transient failures.",
      "tags": ["webhooks", "reliability"],
      "merge": false
    },
    {
      "type": "decision",
      "title": "Use Redis DLQ for failed webhooks",
      "slug": "redis-dlq-failed-webhooks",
      "content": "## Decision\n\nFailed webhooks after 3 retries go to Redis DLQ...",
      "tags": ["webhooks", "redis"],
      "merge": false
    },
    {
      "type": "entity",
      "title": "Payment service",
      "slug": "payment-service",
      "content": "## Webhook system (added 2026-05-12)\n\nSee [[concepts/decisions/webhook-retry-exponential-backoff]]...",
      "merge": true
    }
  ]
}
```

**You press Ctrl+Shift+Alt+W → paste → Ctrl+D.**

```
Created: wiki/concepts/decisions/webhook-retry-exponential-backoff.md
Created: wiki/concepts/decisions/redis-dlq-failed-webhooks.md
Updated: wiki/entities/payment-service.md
[2026-05-12 15:44] capture | Webhook system with retry + DLQ
```

Done. 20 seconds. Two new ADRs permanently in your vault.

---

## Fully automatic via wiki-bridge.py

If you save the Antigravity session to a file, the bridge handles everything:

```bash
# Save session transcript → auto-extract → write wiki
python integrations/universal/wiki-bridge.py \
  --from-file session.txt \
  --tool antigravity

# Or pipe from clipboard (Windows):
Get-Clipboard | python integrations/universal/wiki-bridge.py --tool antigravity
```

Requires `ANTHROPIC_API_KEY`. See [universal/README.md](../integrations/universal/README.md).

---

## Troubleshooting

| Symptom | Fix |
|---------|-----|
| Agent ignores wiki instructions | Ensure instructions.md is fully pasted into system prompt — not just the first section |
| MCP tools not appearing | Restart Antigravity after adding MCP config; check command path |
| `python -m wikictl` not found | Use full path to python in venv, or activate venv in shell |
| Agent writes wrong page type | Review the page type table in instructions.md, re-prompt |
| Captured pages have no wikilinks | Add to instructions: "always link related pages with `[[slug]]` syntax" |

---

## Optional: open captured pages in Obsidian

If you have Obsidian + the official Obsidian CLI installed (Obsidian
Settings → General → "Command line interface"):

- **MCP mode:** add `reveal: true` to the agent's `wiki_capture` calls;
  the freshly-written page is focused in the running Obsidian app.
- **Instruction mode:** instruct the agent to append `--reveal` when
  generating the `wikictl capture` command.

The agent can also call `wiki_open` (MCP) or `wikictl open <slug>`
(shell) to surface any page in Obsidian on demand.

Silent no-op when Obsidian isn't running. See
[obsidian-integration.md](obsidian-integration.md) for the dual-tool
model.
