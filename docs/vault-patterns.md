# Vault patterns — per-project, centralized, hybrid

A "vault" is just the directory where your wiki lives. `wikictl` is
flexible about where that is — you can have one per project, one for
everything, or both at once. This page explains all three patterns and
helps you choose.

---

## How vault discovery works

When you run any `wikictl` command (or an AI tool calls it via MCP),
the vault is found one of two ways:

```
1. WIKI_DIR environment variable is set
   → use that path directly, ignore cwd

2. No WIKI_DIR
   → walk UP from the current directory
   → find the nearest directory that contains .wiki/
   → use that
```

That's it. No config files to update, no registry entries. It's just
directory walking.

---

## Pattern 1 — Per-project wiki

**One wiki per project, living inside the project repository.**

```
C:/projects/
  my-app/
    .wiki/                 ← wikictl finds this automatically
    .git/
    CLAUDE.md              ← agent instructions for this project
    raw/
      vendor-api-docs.pdf
      architecture-rfc.md
    wiki/
      index.md
      log.md
      overview.md
      entities/
        payment-service.md
        user-table.md
      concepts/
        auth-architecture.md
        data-model.md
        decisions/
          use-rs256-for-jwt.md
          use-stripe-not-braintree.md
      sources/
        vendor-api-docs.md
      analyses/
        mobile-auth-edge-cases.md

  other-project/
    .wiki/                 ← completely separate wiki
    wiki/
      ...                  ← different knowledge, no crossover
```

### When to use

- Projects have no shared domain knowledge
- You want git history to include the wiki (committed alongside the code)
- Teams: each team owns their wiki, no shared vault to coordinate
- You're just getting started

### Setup

No configuration needed. Run `wikictl init .` inside any project and you're done.

```bash
cd C:/projects/my-app
wikictl init .
```

For AI tools, no `--wiki-dir` needed in MCP config:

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

When an AI tool calls `wiki_search`, it searches the wiki that belongs to
whichever project is currently open. Switching projects in Cursor means the
tool automatically searches a different wiki.

### What the vault contains

Everything is project-specific. No cross-pollination. The `my-app` wiki knows
nothing about `other-project` and vice versa.

---

## Pattern 2 — Centralised personal brain

**One vault for everything, sitting in your home directory.**

```
C:/Users/you/
  brain/
    .wiki/
    .git/                  ← optional — version-control your brain
    CLAUDE.md
    raw/                   ← all documents ever ingested, from any project
      stripe-api-2025.pdf
      architecture-rfc-001.md
      react-patterns-book.pdf
    wiki/
      index.md
      log.md
      overview.md
      entities/            ← everything named you've ever worked with
        stripe.md
        redis.md
        auth0.md
        react.md
      concepts/            ← your engineering approaches, in general
        authentication-patterns.md
        caching-strategies.md
        error-handling.md
        decisions/         ← choices you make regardless of project
          prefer-rs256-for-jwt.md
          always-validate-with-zod.md
          use-redis-for-sessions.md
      projects/            ← one overview page per project
        my-app.md          ← "my-app uses [[entities/stripe]] and [[entities/redis]]"
        other-project.md
      sources/
        stripe-api-2025.md
        react-patterns-book.md
      analyses/
        oauth-vs-jwt-tradeoffs.md
```

### When to use

- You want a genuine second brain — everything in one place
- Patterns and decisions compound across projects
- Personal use: you are the only "user" of the vault
- You want to ask "what do I know about Redis?" across everything you've ever worked on

### Setup

**Step 1 — Create the vault:**
```bash
wikictl init C:/Users/you/brain
```

**Step 2 — Set `WIKI_DIR` permanently in your shell profile:**

```powershell
# Windows PowerShell — add to $PROFILE
# (find it: echo $PROFILE)
$env:WIKI_DIR = "C:/Users/you/brain"
```

```bash
# macOS/Linux — add to ~/.zshrc or ~/.bashrc
export WIKI_DIR="$HOME/brain"
```

Restart your terminal. Now `wikictl` without any flags works from anywhere:
```bash
cd C:/projects/my-app
wikictl search "JWT authentication"   # → searches ~/brain, not my-app
```

**Step 3 — MCP config (all tools point here automatically):**

Because `WIKI_DIR` is set in your environment, tools that inherit env vars
(Cursor, most terminals) pick it up without any `--wiki-dir` flag:

```json
{
  "mcpServers": {
    "wiki": {
      "command": "python",
      "args": ["-m", "wikictl", "serve-mcp"]
    }
  }
}
```

Or be explicit if your tool doesn't inherit env vars well:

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

### What the vault contains

Cross-project knowledge that compounds over time:

```
After 1 month:
  entities/: your 20 most-used libraries and services documented
  decisions/: 15 ADRs — choices you've made and why
  concepts/: 10 architectural patterns you consistently apply

After 6 months:
  entities/: 60+ entries
  decisions/: 40+ ADRs — a permanent record of your engineering taste
  concepts/: 30+ patterns
  projects/: every project you've worked on, cross-linked

After 1 year:
  A searchable map of everything you've built and learned
  Every new project starts from a base of hard-won knowledge
```

### The projects/ directory

Since all projects share one vault, create a lightweight overview page
per project that links the global knowledge to this specific project:

```markdown
---
type: overview
title: my-app project
slug: my-app
created: 2026-01-15
---

# my-app

E-commerce backend. See [[entities/stripe]] for payment integration,
[[entities/redis]] for session storage, [[entities/postgres]] for DB.

## Key decisions for this project

- [[concepts/decisions/prefer-rs256-for-jwt]] (also used here)
- [[concepts/decisions/my-app-use-uuid-pks]] (project-specific override)

## Project-specific notes

The auth service here runs on port 3001 and wraps [[entities/auth0]].
```

---

## Pattern 3 — Hybrid (recommended)

**Central brain for cross-project knowledge. Per-project wikis for local detail.
Two MCP entries. The agent writes to the right one.**

```
C:/Users/you/
  brain/                          ← CENTRAL: your engineering knowledge
    wiki/
      concepts/decisions/
        prefer-rs256-for-jwt.md   ← "I always use RS256 on any project"
        always-use-zod.md         ← "I always validate with Zod"
      entities/
        stripe.md                 ← "what Stripe is, how I use it generally"
        redis.md
      projects/
        my-app.md                 ← overview, links to local + global pages

C:/projects/my-app/
  .wiki/                          ← LOCAL: my-app specific
  wiki/
    concepts/decisions/
      my-app-uuid-primary-keys.md ← "specifically in my-app, we use UUIDs"
    entities/
      payment-service.md          ← "my-app's internal payment service"
      user-table.md               ← "my-app's DB table schema"
    analyses/
      checkout-retry-logic.md     ← investigation specific to my-app
```

### The split rule (simple)

```
"Would this be true on any project I work on?"
  YES → write to ~/brain
  NO  → write to project wiki
```

Examples:

| Knowledge | Where it goes | Why |
|-----------|--------------|-----|
| "Use RS256 over HS256" | brain | You'd make this choice on any project |
| "my-app's payment-service endpoint is /api/v2/pay" | project | Only true here |
| "Redis TTL strategy for sessions" | brain | General pattern |
| "my-app uses 24h TTL specifically" | project | Project-specific value |
| "Stripe webhook signature validation" | brain | Any Stripe project |
| "my-app's webhook secret is stored in AWS Secrets" | project | Local deployment detail |
| "React hooks pattern for data fetching" | brain | You use this everywhere |
| "my-app's usePayment() hook implementation" | project | This codebase only |

### Setup

**Step 1 — Create both vaults:**
```bash
wikictl init C:/Users/you/brain
wikictl init C:/projects/my-app
```

**Step 2 — Set WIKI_DIR for the brain (default):**
```powershell
$env:WIKI_DIR = "C:/Users/you/brain"
```

**Step 3 — MCP config with two entries (distinct tool namespaces):**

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

Without `--tool-prefix`, both servers register tool names like `wiki_search`
and the client can't distinguish them. With `--tool-prefix project_`, the
second server's tools become `project_wiki_search`, `project_wiki_capture`,
etc.

The second entry has no `--wiki-dir`, so it walks up from cwd and finds the
project's own `.wiki/`.

**Step 4 — Use the hybrid rules file:**

Copy `integrations/cursor/wiki-brain-hybrid.mdc` to `.cursor/rules/` in your
project. It tells the AI which tools map to which vault.

### How the agent uses both

```
You ask: "Help me implement the checkout retry logic."

Agent:
  wiki_search("checkout retry", limit=4)          ← searches brain
  → returns: general-retry-patterns.md, circuit-breaker-concept.md

  wiki_project_search("checkout retry", limit=4)  ← searches project wiki
  → returns: payment-service.md, checkout-flow.md

Agent reads all 4 pages. Has both general patterns AND project specifics.
```

```
Session ends. Agent captures:

  wiki_capture(...)          → writes "retry-with-exponential-backoff.md"
                               to ~/brain (general pattern)

  wiki_project_capture(...)  → writes "checkout-retry-logic.md"
                               to my-app wiki (project specifics)
```

---

## Choosing a pattern

```
Are you one person or a team?
├── Team
│   └── Use Pattern 1 (per-project) — each team owns their wiki
└── One person
    ├── Do you work on multiple projects?
    │   ├── YES — Do you want cross-project knowledge to compound?
    │   │   ├── YES (recommended) → Pattern 3 (hybrid)
    │   │   └── NO               → Pattern 1 (per-project)
    │   └── NO (one project only) → Pattern 1 or 2, doesn't matter much
    └── Do you want a permanent second brain?
        └── YES → Pattern 2 (centralised) or Pattern 3 (hybrid)
```

Most individuals: **start with Pattern 2** (centralized, simpler), graduate to
**Pattern 3** (hybrid) when projects get large enough to need their own
isolated wikis.

---

## Switching between patterns

### Upgrading from per-project → centralised

```bash
# 1. Create the brain vault
wikictl init C:/Users/you/brain

# 2. Copy existing project wikis into the brain (optional)
cp -r C:/projects/my-app/wiki/* C:/Users/you/brain/wiki/
cp -r C:/projects/my-app/raw/*  C:/Users/you/brain/raw/

# 3. Reindex the brain
cd C:/Users/you/brain
wikictl reindex

# 4. Set WIKI_DIR
$env:WIKI_DIR = "C:/Users/you/brain"
```

### Upgrading from centralised → hybrid

```bash
# 1. Keep the brain as-is

# 2. Create a project wiki
wikictl init C:/projects/my-app

# 3. Move project-specific pages into the project wiki (optional)
#    (brain keeps the general ones)

# 4. Update MCP config to add the second entry (see setup above)
```

---

## Environment variable reference

| Variable | Effect |
|----------|--------|
| `WIKI_DIR` | Override vault discovery — use this path for all commands |

Set it in your shell profile to make it permanent. Unset it (or don't set it)
to fall back to auto-detect from cwd.
