# LLMWiki as your second brain

Turn your wiki into a centralised vault that grows automatically across
every AI tool you use. Work in Cursor, Copilot, Antigravity, or Claude
Code — the wiki captures what was learned, and your next session in any
tool starts already knowing what the last one figured out.

---

## How it works

Every integration follows the same two-path model:

```
WRITE PATH (vault grows)              READ PATH (context flows in)
─────────────────────────────         ──────────────────────────────
You work in any AI tool               Session starts
  ↓                                     ↓
Agent observes: decisions,            Agent calls wiki_search
concepts, entities discovered           ↓
  ↓                                   3-8 targeted pages returned
wiki_capture (MCP) or                   ↓
wikictl capture (CLI)                 Tool answers with your specific
  ↓                                   domain knowledge — no re-explaining
Vault grows. Knowledge compounds.
```

---

## The MCP server — you don't run it

The MCP server is not a daemon. You don't start it. Claude Code and Cursor
spawn it automatically as a subprocess when a session opens, and kill it
when the session closes. Nothing to manage.

---

## Tool support at a glance

| Tool | MCP | Auto-capture | Manual effort | Setup guide |
|------|-----|-------------|---------------|-------------|
| **Claude Code** | ✅ native | ✅ fully automatic | None | [setup-claude-code.md](setup-claude-code.md) |
| **Cursor** | ✅ native | ✅ fully automatic | None | [setup-cursor.md](setup-cursor.md) |
| **Antigravity** | ✅ if supported | ✅ automatic | None | [setup-antigravity.md](setup-antigravity.md) |
| **GitHub Copilot** | ❌ not yet | ⚡ one keystroke | ~20 sec/session | [setup-copilot.md](setup-copilot.md) |
| **Any tool** | — | ⚡ via wiki-bridge.py | ~0 sec (needs API key) | [universal README](../integrations/universal/README.md) |

---

## With Obsidian as a graphical front-end (optional)

The vault is plain markdown — Obsidian opens it as-is, no setup
required. Run `wikictl init --obsidian <path>` instead of plain `init`
for a clean default Obsidian config. AI agents can call
`wiki_capture(reveal=true)` to focus newly-written pages in the running
app, or `wiki_open(page=...)` to bring any page to the foreground.

→ Full guide: [obsidian-integration.md](obsidian-integration.md)

## Vault patterns — where does the wiki live?

Three options, all supported today:

### Pattern 1 — Per-project
Each project has `.wiki/` in its root. Auto-detected. Isolated.
```
C:/projects/my-app/     → its own wiki
C:/projects/other/      → separate wiki
```

### Pattern 2 — Centralised brain (recommended for individuals)
One vault at `~/brain`. Set `WIKI_DIR` once, never pass `--wiki-dir` again.
```powershell
$env:WIKI_DIR = "C:/Users/you/brain"   # PowerShell $PROFILE
```
All tools, all projects → one vault. Knowledge compounds across everything.

### Pattern 3 — Hybrid
Central brain for cross-project knowledge + per-project wikis for local detail.
Two MCP entries. The agent writes to the right one.
```
~/brain/         ← "I always use RS256 for JWT" (true on any project)
my-app/.wiki/    ← "my-app's payment-service endpoint is /api/v2/pay"
```

→ Full detail and decision flowchart: **[vault-patterns.md](vault-patterns.md)**

---

## Quick-start by tool

### Claude Code (0 minutes — already works)

If you have `wikictl` installed and `CLAUDE.md` from `wikictl init`,
Claude Code already maintains your wiki automatically. Add the MCP server
to `~/.claude/settings.json` and you're done.

→ [setup-claude-code.md](setup-claude-code.md)

### Cursor (5 minutes)

1. Copy `integrations/cursor/wiki-brain.mdc` → `.cursor/rules/`
2. Add MCP server to Cursor Settings → MCP
3. Done — fully automatic from here

→ [setup-cursor.md](setup-cursor.md)

### Copilot + VS Code (10 minutes)

1. Copy `integrations/vscode-copilot/copilot-instructions.md` → `.github/`
2. Copy `integrations/vscode-copilot/tasks.json` → `.vscode/`
3. Bind `Ctrl+Shift+Alt+W` to the capture task
4. At session end: ask Copilot for capture JSON → one keystroke

→ [setup-copilot.md](setup-copilot.md)

### Antigravity (5 minutes)

- With MCP: same as Cursor
- Without MCP: paste `integrations/antigravity/instructions.md` as agent
  instructions; capture at session end with one CLI command

→ [setup-antigravity.md](setup-antigravity.md)

### Any other tool

```bash
# Save session transcript → auto-extract → write wiki
python integrations/universal/wiki-bridge.py --from-file session.txt
```

Requires `ANTHROPIC_API_KEY`. See [integrations/universal/README.md](../integrations/universal/README.md).

---

## Capture format (for all tools)

Every tool uses the same JSON spec passed to `wiki_capture` (MCP) or
`wikictl capture` (CLI):

```json
{
  "session_summary": "one sentence describing what was accomplished",
  "tool": "cursor | copilot | antigravity | claude-code | unknown",
  "log_kind": "capture | decision | ingest | review",
  "pages": [
    {
      "type": "entity | concept | decision | source | analysis",
      "title": "Human-readable title",
      "slug": "slug-format-title",
      "content": "## Section\n\nMarkdown body.",
      "tags": ["tag1"],
      "merge": true
    }
  ]
}
```

`merge: true` → append new content as a dated section to existing page.  
`merge: false` → create fresh (or overwrite if exists).

---

## Selective injection — injecting only what's relevant

Don't dump the entire vault into every session. The correct pattern:

```
task signal → wiki_search (top 6) → wiki_backlinks (expand) → 3-8 pages injected
```

At 300 pages, a full dump is 60k+ lines of noise. A targeted search returns
5 laser-focused pages. That's the difference between a distracted assistant
and an expert one.

---

## What a week looks like

```
Monday   — Cursor: rate limiting session
           + wiki/concepts/decisions/use-redis-sorted-sets-rate-limiting.md
           + wiki/entities/rate-limiter-middleware.md

Tuesday  — Copilot: auth session
           + wiki/concepts/decisions/use-rs256-for-jwt.md
           ~ wiki/concepts/auth-architecture.md (updated)

Wednesday — Claude Code: ingested vendor PDF
           + wiki/sources/stripe-api-2025.md
           ~ wiki/entities/stripe.md (updated with source citation)

Thursday — Cursor: webhook session
           + wiki/concepts/decisions/webhook-retry-exponential-backoff.md
           ~ wiki/entities/payment-service.md (updated)

Friday   — Any tool: "what do I know about Stripe?"
           wiki_search("stripe") → 4 pages → complete picture
           No re-explaining. No hunting through old notes.
```

---

## More detail

- **[vault-patterns.md](vault-patterns.md)** — all three patterns with directory trees, setup steps, and the decision flowchart
- **[setup-claude-code.md](setup-claude-code.md)** — Claude Code guide
- **[setup-cursor.md](setup-cursor.md)** — Cursor guide
- **[setup-copilot.md](setup-copilot.md)** — Copilot + VS Code guide
- **[setup-antigravity.md](setup-antigravity.md)** — Antigravity guide
- **[faq.md](faq.md)** — MCP server, Claude API, automation, vault size, troubleshooting
