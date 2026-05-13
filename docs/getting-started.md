# Getting started

This walkthrough creates a wiki, ingests one source with Claude Code, and
runs a query. ~10 minutes end-to-end.

## Prerequisites

- Python 3.11+
- [Claude Code](https://claude.com/claude-code) installed (or any LLM agent
  that can read `CLAUDE.md` and shell out to a CLI)
- Optional: [Obsidian](https://obsidian.md/) for browsing the wiki
  graphically. If you have it, scaffold the vault with
  `wikictl init --obsidian <path>` for clean defaults — see
  [obsidian-integration.md](obsidian-integration.md).

## 1. Install `wikictl`

From source (currently the only option):

```bash
git clone <this-repo>
cd wikictl
pip install -e .
```

Verify:

```bash
wikictl --help
```

## 2. Create your wiki

```bash
wikictl init ~/my-team-wiki
cd ~/my-team-wiki
```

You now have:

```
my-team-wiki/
├── CLAUDE.md          # tells the agent how to maintain this wiki
├── .wiki/
│   └── config.toml
├── .gitignore
├── raw/               # drop source docs here
└── wiki/              # the agent will write here
    ├── index.md
    ├── log.md
    ├── overview.md
    ├── entities/
    ├── concepts/
    ├── sources/
    └── analyses/
```

The `CLAUDE.md` file is the agent's instruction manual. Open it and skim —
it's the heart of the product.

## 3. Drop a source into `raw/`

Grab any markdown document you want to ingest. Could be:

- a web article saved via [Obsidian Web Clipper](https://obsidian.md/clipper)
- a meeting transcript
- your own notes
- a research paper (convert to markdown first with `pandoc`)

For this walkthrough, create a tiny fake source:

```bash
cat > raw/acme-kickoff-2026-04-14.md <<'EOF'
# Acme Corp — Kickoff Meeting Notes
Date: 2026-04-14
Attendees: Alice (our PM), Bob (our eng), Carol (Acme CTO)

## Context
Acme Corp is a 450-person manufacturing analytics company in Chicago.
They signed a 3-year deal with us in March 2024 and are expanding usage.

## Key decisions
- Acme will roll out Product X to 5 additional plants by end of Q3 2026.
- They want a named CSM. We committed to assigning one by 2026-05-01.
- Pricing: 22% volume discount off list, same as previous tier.

## Open items
- Security questionnaire due 2026-04-28.
- Migration path for their legacy MES data — TBD with Bob.
EOF
```

## 4. Open Claude Code and ingest

In the wiki directory:

```bash
claude
```

Then say:

> ingest raw/acme-kickoff-2026-04-14.md

Claude will:

1. Read `CLAUDE.md` and understand the wiki conventions.
2. Read the raw file.
3. Call `wiki_affected raw/acme-kickoff-2026-04-14.md` (or shell out to
   `wikictl affected ...`) to see what existing pages might be relevant.
   On your first ingest there are none — it's a fresh wiki.
4. Discuss the key takeaways with you. It might ask:
   > "Want me to emphasize the renewal timing or the pricing tier?"
5. Write `wiki/sources/acme-kickoff-2026-04-14.md` — a structured summary.
6. Create `wiki/entities/acme-corp.md` (new entity).
7. Create or update `wiki/entities/alice.md`, `bob.md`, `carol.md` if you
   decide to track people.
8. Create `wiki/concepts/pricing-strategy.md` if pricing looks like a
   concept worth tracking.
9. Run `wiki_index` to refresh `wiki/index.md`.
10. Run `wiki_log_append ingest "Acme kickoff 2026-04-14" --pages=...`.

**You** stay in the loop. Claude will surface its plan and ask before
writing large amounts of content. Redirect it if it's off track.

## 5. Inspect what happened

After Claude is done, check:

```bash
# High-level stats.
wikictl status

# See the log entry.
wikictl log --tail 1

# What links to the new Acme page?
wikictl backlinks entities/acme-corp

# Open in Obsidian (optional — or any markdown editor).
obsidian ~/my-team-wiki
```

Your `wiki/` directory now has ~4-6 new pages, all cross-linked, all citing
back to the raw source.

## 6. Ask a question

```bash
wikictl search "Acme pricing"
```

You'll get a ranked list of pages with snippets.

Or, in Claude Code, just ask:

> what's our pricing tier for Acme?

Claude will call `wiki_search`, read the top pages, and give you an answer
with citations. If the answer is non-trivial, it will offer to file it back
as a new page under `wiki/analyses/`.

## 7. Lint periodically

After you've ingested a few sources:

```bash
wikictl lint
```

You'll see categories: `orphan`, `contradiction`, `uncited`,
`broken-link`, `stale`, `un-ingested`, `missing-source`. Work through them
with Claude. See [workflows.md](workflows.md#lint-workflow).

## 8. Commit to git

The wiki directory is initialized as a git repo. Commit your first batch:

```bash
git add -A
git commit -m "First ingest: Acme kickoff"
```

You get version history, branching, and easy recovery for free.

## Onboarding shortcuts

Three commands cut a lot of setup friction:

```bash
# 1. Check everything is wired up — Python, vault, MCP, Obsidian, integrations
wikictl doctor

# 2. Wire up multiple AI tools at once
wikictl install-integration all
wikictl install-integration all --tools cursor,copilot

# 3. Generate the MCP config snippet for your tool — no copy-pasting from docs
wikictl mcp-config cursor --pattern centralised
wikictl mcp-config claude-code --pattern hybrid
```

Run `wikictl doctor` whenever something feels off — it's the fastest
way to triage "is my setup correct?".

## Next steps

- **[concepts.md](concepts.md)** — understand why the architecture is
  structured the way it is.
- **[workflows.md](workflows.md)** — the ingest/query/lint loops in detail.
- **[scenarios.md](scenarios.md)** — complete walkthroughs for a few
  real-world use cases.
- **[second-brain.md](second-brain.md)** — wire the wiki into Cursor,
  Copilot, Claude Code, Antigravity.
- **[obsidian-integration.md](obsidian-integration.md)** — use Obsidian
  as a graphical front-end.
- **[mcp-integration.md](mcp-integration.md)** — MCP technical reference
  (tool schemas, transport, troubleshooting).
