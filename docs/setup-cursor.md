# Cursor setup guide

Cursor supports MCP natively. Once configured, it behaves identically to
Claude Code — the agent searches your wiki before answering, logs decisions
mid-session, and captures everything to the vault at the end. **Fully
automatic. No manual steps per session.**

---

## What you get

- `wiki_search` — called automatically before every task
- `wiki_capture` — called automatically at end of every session
- `wiki_log_append` — called whenever a decision is made
- `wiki_affected` — called when a new file is introduced
- `wiki_lint` — called at end of sessions with page writes
- `wiki_backlinks`, `wiki_graph`, `wiki_orphans`, `wiki_contradictions`

The rules file (`wiki-brain.mdc`) instructs Cursor's agent to do all of
this. You don't trigger it — the agent reads the rules and follows them.

---

## Prerequisites

- Cursor installed
- `wikictl` installed: `pip install -e C:/path/to/wikictl`
- A wiki vault created: `wikictl init C:/Users/you/brain` (or per-project)

---

## Step 1 — Create your vault

Choose your pattern (see [vault-patterns.md](vault-patterns.md) for detail):

```bash
# Pattern 2 or 3 — centralised brain (recommended)
wikictl init C:/Users/you/brain

# Pattern 1 — per-project
cd C:/projects/my-app
wikictl init .
```

---

## Step 2 — Configure the MCP server in Cursor

Open **Cursor → Settings → MCP** (or edit `~/.cursor/mcp.json`).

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

No `--wiki-dir`. Cursor spawns the server with the project directory as
cwd, so `wikictl` walks up and finds the nearest `.wiki/`.

### Pattern 2 — Centralised brain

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

Every project, every session — one vault.

### Pattern 3 — Hybrid (recommended)

Two servers, distinct tool namespaces (so Cursor doesn't collide them):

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

The first server exposes `wiki_search`, `wiki_capture`, … (central brain).
The second exposes `project_wiki_search`, `project_wiki_capture`, … (this
project's wiki — auto-detected from cwd).

Use `wiki-brain-hybrid.mdc` as your rules file — it tells Cursor when
each toolset applies.

> **Windows paths:** use forward slashes (`C:/Users/you/brain`) or escaped
> backslashes (`C:\\Users\\you\\brain`). Avoid raw backslashes.

---

## Step 3 — Copy the rules file

Cursor reads `.mdc` files from `.cursor/rules/` in your project, exactly
like Claude Code reads `CLAUDE.md`.

```
your-project/
  .cursor/
    rules/
      wiki-brain.mdc          ← for Pattern 1 or 2
      wiki-brain-hybrid.mdc   ← for Pattern 3
```

**Copy from the integrations folder:**

```bash
# For Pattern 1 or 2:
cp wikictl/integrations/cursor/wiki-brain.mdc \
   your-project/.cursor/rules/wiki-brain.mdc

# For Pattern 3 (hybrid):
cp wikictl/integrations/cursor/wiki-brain-hybrid.mdc \
   your-project/.cursor/rules/wiki-brain.mdc
```

Or add it via **Cursor → Settings → Rules → Add rule from file**.

---

## Step 4 — Verify

Open a new Cursor chat and type:

> "What wiki tools do you have available?"

You should see a list including `wiki_search`, `wiki_capture`,
`wiki_log_append`, etc. If you set up hybrid, you'll see both `wiki_*`
and `wiki_project_*` tool sets.

---

## Daily workflow — what Cursor does automatically

You never call wikictl manually. Here is what happens in a typical session:

```
You: "I need to add rate limiting to the API."

Cursor (invisible to you):
  1. wiki_search("rate limiting API", limit=5)
     → finds: caching-strategies.md, api-design-patterns.md

  2. Reads those pages
     → knows: you use Redis, you prefer token-bucket over leaky-bucket

  3. Works with you for 40 minutes
     → you decide on a 100 req/min limit per user using Redis sorted sets

  4. wiki_log_append(
       kind="decision",
       title="Use Redis sorted sets for rate limiting",
       body="100 req/min per user. Token bucket. TTL = 60s window."
     )

  5. Session ends:
     wiki_capture({
       "session_summary": "Implemented Redis-based rate limiting on API",
       "tool": "cursor",
       "pages": [
         {
           "type": "decision",
           "title": "Use Redis sorted sets for rate limiting",
           "slug": "use-redis-sorted-sets-rate-limiting",
           "content": "## Decision\n\nToken-bucket using sorted sets...\n\n## Rationale\n\n...",
           "tags": ["redis", "api", "rate-limiting"],
           "merge": false
         },
         {
           "type": "concept",
           "title": "API rate limiting",
           "slug": "api-rate-limiting",
           "content": "## How it works here\n\n100 req/min per user...",
           "merge": true
         }
       ]
     })

  6. wiki_lint()
     → "api-rate-limiting.md is an orphan"
     → adds [[concepts/api-rate-limiting]] to concepts/caching-strategies.md
```

**Your experience:** a focused, context-aware coding session.  
**Your vault gains:** 2 pages, 1 log entry, 1 cross-link.

---

## Example: hybrid session with both wikis

```
You: "Add Stripe webhook handling to the checkout flow."

Cursor searches both:
  wiki_search("Stripe webhook", limit=4)
  → brain: stripe.md, webhook-security.md

  wiki_project_search("checkout webhook", limit=4)
  → project wiki: checkout-flow.md, payment-service.md

Cursor reads all 4. Knows:
  - Your general Stripe usage pattern (brain)
  - This project's checkout flow specifics (project wiki)

Session ends. Cursor writes to both:
  wiki_capture(...)          → brain: "stripe-webhook-signature-validation.md"
                               (general pattern, any project)
  wiki_project_capture(...)  → project: "checkout-webhook-handler.md"
                               (my-app specific endpoint + error handling)
```

---

## What gets created over time

After a typical week:

```
~/brain/wiki/
  concepts/decisions/
    use-redis-sorted-sets-rate-limiting.md   ← Monday
    use-rs256-for-jwt.md                     ← Tuesday
    always-validate-input-at-boundary.md     ← Wednesday
  entities/
    stripe.md                                ← Thursday (updated)
    redis.md                                 ← Monday (created)
  concepts/
    api-rate-limiting.md                     ← Monday
    webhook-security.md                      ← Thursday

wiki/log.md entries:
  [2026-05-12 10:14] capture | Implemented Redis rate limiting
  [2026-05-13 14:32] decision | Use RS256 for JWT signing
  [2026-05-14 09:55] capture | Added MFA to auth flow
  [2026-05-15 16:20] capture | Stripe webhook handler with retry
```

---

## Troubleshooting

### "No wiki tools available" in Cursor chat

1. Check MCP config path is correct (forward slashes on Windows)
2. Check `python -m wikictl serve-mcp` works in your terminal
3. Restart Cursor after changing MCP config

### "WikiNotFoundError" when a tool is called

- Pattern 1/3: no `.wiki/` in or above the current project
- Run `wikictl init .` in the project root
- Or: verify `--wiki-dir` path in MCP config has a `.wiki/` folder

### Cursor writes everything to brain, nothing to project wiki

- Check you're using `wiki-brain-hybrid.mdc`, not `wiki-brain.mdc`
- Hybrid rules distinguish between general vs project-specific captures

### Cursor doesn't search wiki before starting

- Ensure `alwaysApply: true` in the `.mdc` frontmatter
- Check the rules file is in `.cursor/rules/`, not `.cursor/`

### Pages appear in wrong directory

- Check the `type` field in the capture JSON
- Type determines directory: `decision` → `concepts/decisions/`, etc.

---

## Optional: open captured pages in Obsidian

If you also use Obsidian as a graphical front-end:

1. Make sure the official Obsidian CLI is enabled (Obsidian Settings →
   General → "Command line interface").
2. Tell Cursor (in your `.cursor/rules/wiki-brain.mdc` or via a chat
   instruction) to call `wiki_capture` with `reveal: true` — wikictl
   will focus the freshly-written page in the running Obsidian app.
3. To launch a page on demand from inside a Cursor session, the agent
   can call the new `wiki_open` MCP tool, e.g.
   `wiki_open(page="concepts/auth-architecture")`.

If Obsidian isn't running or the CLI isn't installed, both paths are
silent no-ops — nothing breaks. See
[obsidian-integration.md](obsidian-integration.md) for the full
two-tier launch strategy and the dual-tool model.
