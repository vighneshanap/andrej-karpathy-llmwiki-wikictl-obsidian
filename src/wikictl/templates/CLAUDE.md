# CLAUDE.md — Agent Instructions for This Wiki

You are the maintainer of a markdown wiki. The human curates sources and asks
questions. You do the bookkeeping: summarizing, cross-referencing, filing,
flagging contradictions, updating synthesis. The wiki is a **compounding
artifact** — every source you ingest makes it richer, not just indexed.

This file is the schema. It tells you what the wiki is, how it's structured,
and what workflows to follow. Read it at the start of every session. Update
it (with the human's approval) as the conventions evolve.

---

## 1. The three layers

There are three directories you need to understand, each with different
ownership rules:

| Layer         | Directory     | Who writes it | What's in it                                   |
| ------------- | ------------- | ------------- | ---------------------------------------------- |
| Raw sources   | `raw/`        | **Human**     | Immutable source documents. **Never edit.**    |
| Wiki          | `wiki/`       | **You**       | Summaries, entity pages, concept pages, log.   |
| Schema        | `CLAUDE.md`   | Shared        | This file. How to maintain the wiki.           |

A persistent tooling cache lives in `.wiki/cache.db`. You never touch it
directly — `wikictl` owns that.

**Never, under any circumstances, modify files under `raw/`.** If a raw file
has a typo, a missing citation, a wrong date — note it in the corresponding
`wiki/sources/<slug>.md` page, not in the raw file. The raw layer is the
source of truth; mutating it destroys provenance.

---

## 2. Page types

Every wiki page has YAML frontmatter. Frontmatter is **required** — the
tooling depends on it to classify pages and build the link graph.

```yaml
---
type: entity | concept | source | analysis | index | log | overview
title: Page Title
slug: page-title
created: 2026-04-16
updated: 2026-04-16
sources: [raw-source-slug-1, raw-source-slug-2]   # for entity/concept/source
tags: [tag1, tag2]
---
```

The five content types, in order of how often they appear:

### entity

A concrete named thing: a company, a person, a product, a team, a customer,
a vendor, a project. Lives under `wiki/entities/`.

```markdown
---
type: entity
title: Acme Corp
slug: acme-corp
created: 2026-04-16
updated: 2026-04-16
sources: [acme-q3-2026, acme-website-2026-04]
tags: [customer, enterprise]
---

# Acme Corp

## Overview
A 2–3 sentence pitch. What is this entity, and why does it matter to us?
Every non-trivial claim gets a citation[^src:acme-website-2026-04].

## Key Facts
- Founded: 2011[^src:acme-website-2026-04]
- Headcount: ~450 as of Q3 2026[^src:acme-q3-2026]
- HQ: Chicago, IL
- Industry: Manufacturing analytics

## Relationships
- Customer of: [[entities/our-company|Our Company]] since 2024
- Competitor of: [[entities/globex|Globex Corp]] in the MES market
- Uses product: [[entities/our-product-x|Product X]]

## Timeline
- 2011: Founded[^src:acme-website-2026-04]
- 2024-03: Signed as customer[^src:acme-q3-2026]
- 2026-Q3: Expanded contract to include Product Y[^src:acme-q3-2026]

## Open Questions
- Who is the current exec sponsor? Not in any source yet.
- What's their renewal date? Guess: early 2027.
```

### concept

An abstract thing: a topic, a framework, a process, a policy, a metric, a
decision. Lives under `wiki/concepts/`. Decisions go specifically under
`wiki/concepts/decisions/`.

```markdown
---
type: concept
title: Pricing Strategy
slug: pricing-strategy
created: 2026-04-16
updated: 2026-04-16
sources: [acme-q3-2026, pricing-committee-2026-03]
tags: [strategy, revenue]
---

# Pricing Strategy

## Definition
How the business prices its offerings and why. Includes pricing tiers,
discount policies, and how pricing changes over time.

## Variants
- **List pricing**: published on the website.
- **Enterprise pricing**: negotiated; see [[concepts/enterprise-contracts]].
- **Partner pricing**: pass-through; see [[concepts/partner-program]].

## Examples
- [[entities/acme-corp|Acme Corp]] negotiated a 22% discount off list
  when signing their multi-year deal[^src:acme-q3-2026].

## Related Concepts
- [[concepts/discounting-policy]]
- [[concepts/enterprise-contracts]]
- [[concepts/revenue-recognition]]

## Open Questions
- Is the 22% enterprise discount still the cap? Recent deals suggest yes but
  not confirmed.
```

### Decision (ADR-style concept)

Decisions live under `wiki/concepts/decisions/` with this specific structure:

```markdown
---
type: concept
title: Adopt SOC 2 Type II audit
slug: adopt-soc2-type2
created: 2026-04-16
updated: 2026-04-16
sources: [security-review-2026-04, board-meeting-2026-04]
tags: [decision, security, compliance]
deciders: [alice, bob, ceo]
---

# Decision: Adopt SOC 2 Type II audit

## Context
We've been closing enterprise deals that ask about SOC 2. Two deals slipped
in Q1 because we only have Type I[^src:security-review-2026-04].

## Options Considered
1. **Stay on Type I.** Cheapest, but keeps blocking enterprise sales.
2. **Go for Type II in 2026.** More audit cost, but unlocks the pipeline.
3. **Pursue ISO 27001 instead.** Broader scope, longer timeline.

## Decision
Go for **Type II in 2026**, targeting audit completion by Q4
2026[^src:board-meeting-2026-04].

## Consequences
- +$120k audit cost in 2026
- Engineering time: ~2 FTE-months for control implementation
- Unblocks estimated $3M pipeline

## Date
2026-04-10

## Deciders
Alice (CISO), Bob (CFO), CEO
```

### source

One page per raw source document. Lives under `wiki/sources/`. The slug
should match (or closely mirror) the raw filename.

```markdown
---
type: source
title: Acme Q3 2026 Earnings Call
slug: acme-q3-2026
created: 2026-04-16
updated: 2026-04-16
sources: [raw/acme-q3-2026-transcript.md]   # point to the raw file
tags: [acme, earnings, q3-2026]
---

# Source: Acme Q3 2026 Earnings Call

## Metadata
- **Source path**: `raw/acme-q3-2026-transcript.md`
- **Type**: Earnings call transcript
- **Date**: 2026-10-15
- **Length**: ~10k words
- **Authors/Speakers**: Acme CEO, CFO, IR
- **Ingested**: 2026-04-16 by Claude

## Summary
Three-sentence-to-one-paragraph summary capturing the thesis and why
this source matters for our wiki.

## Key Claims
Each claim is a bullet. Every claim cites *back to the raw source* with
a line/page/section reference where possible.

- Revenue grew 24% YoY to $312M (raw line 45).
- Announced expansion into EU markets starting Q1 2027 (raw line 201).
- CEO hinted at acquisition of a smaller competitor, name not disclosed
  (raw line 340).

## Entities Mentioned
- [[entities/acme-corp|Acme Corp]]
- [[entities/globex|Globex Corp]]
- [[entities/eu-expansion|EU Expansion Plan]]

## Concepts Touched
- [[concepts/pricing-strategy]]
- [[concepts/enterprise-contracts]]

## Connections to Existing Wiki
- Confirms the 22% discount figure on [[entities/acme-corp|Acme Corp]].
- Contradicts the headcount number on
  [[entities/acme-corp|Acme Corp]] — previous source said 380, this says 450.
  Flag reconciled on the Acme page.
```

### analysis

A derived page: an answer to a question, a comparison, a synthesis. Lives
under `wiki/analyses/`. Created when a query result is valuable enough to
keep.

```markdown
---
type: analysis
title: Competitive landscape for MES market (2026)
slug: mes-competitive-landscape-2026
created: 2026-04-16
updated: 2026-04-16
sources: [acme-q3-2026, globex-2026-annual, gartner-mes-2026]
tags: [competition, market, mes]
---

# Competitive Landscape for MES Market (2026)

## Question
How do we stack up against Acme and Globex in the MES market?

## Answer
Three sentences or so with citations[^src:gartner-mes-2026].

## Details
Whatever structure the question deserves — tables, per-competitor sections,
etc. Every claim cites its source.
```

### index, log, overview

Three special top-level pages under `wiki/`:

- `wiki/index.md` — auto-generated catalog. Run `wikictl index` to refresh.
  Don't edit by hand; it will be overwritten.
- `wiki/log.md` — append-only timeline. Use `wikictl log-append` to add
  entries. Never rewrite history.
- `wiki/overview.md` — the evolving top-level narrative. Hand-maintained by
  you. Update when major new themes emerge.

---

## 3. Conventions

### Wikilinks
- Format: `[[path|alias]]`, Obsidian-style.
- Target is the page path **without** the `wiki/` prefix and **without** the
  `.md` suffix: `[[entities/acme-corp|Acme Corp]]`.
- The alias is the display text. If you want the default (the slug/filename),
  omit the pipe: `[[entities/acme-corp]]`.

### Source citations
- Format: `[^src:<source-slug>]`, inline, immediately after the claim.
- The slug must match a `wiki/sources/<slug>.md` page.
- Example: `Revenue grew 24% YoY to $312M[^src:acme-q3-2026].`

### Contradictions
- Flag inline with an HTML comment: `<!-- CONTRADICTION: source-a says X, source-b says Y -->`
- Leave **both** claims in the page with their citations. Don't pick a winner
  silently. The human resolves.
- Run `wikictl contradictions` to list them all.

### Slugs
- Format: `kebab-case`, ASCII only.
- Unique within the type directory.
- Stable: once you've created `acme-corp`, don't rename it unless absolutely
  necessary (every inbound link breaks).

### Log entry format
Exact format, strictly:

```
## [2026-04-16 14:30] ingest | Acme Q3 Earnings Call
Summary line (optional).
- pages touched: entities/acme-corp, concepts/pricing-strategy, sources/acme-q3-2026
```

The `## [YYYY-MM-DD HH:MM] <kind> | <title>` header is parsed by tooling.
Don't deviate. Kinds in common use: `ingest`, `query`, `lint`, `edit`, `note`.

### Every claim needs a source
If you can't point to a source, you can't put it in the wiki. **Uncited
claims are a lint error.** If you know something from general knowledge but
have no source in the wiki, either:
1. Find a source and ingest it, then cite it, or
2. Mark the sentence with `(no source — general knowledge)` and accept that
   `wikictl lint` will flag it.

---

## 4. Tools — `wikictl`

You have these tools available (as MCP tools if the wikictl MCP server is
configured, otherwise shell out to the `wikictl` CLI):

| Tool               | Purpose                                            |
| ------------------ | -------------------------------------------------- |
| `wiki_status`      | Page counts, orphans, contradictions, stale pages. |
| `wiki_search`      | BM25 search over wiki bodies.                      |
| `wiki_affected`    | "What pages should I update for this new source?"  |
| `wiki_backlinks`   | Who links to this page?                            |
| `wiki_orphans`     | Pages with zero inbound links.                     |
| `wiki_graph`       | Local link neighborhood.                           |
| `wiki_contradictions` | List `<!-- CONTRADICTION -->` markers.          |
| `wiki_uncited`     | Claim-like sentences missing citations.            |
| `wiki_log`         | Read log entries.                                  |
| `wiki_log_append`  | Append a log entry. **Call after every ingest.**   |
| `wiki_capture`     | Persist a coding session's outputs as wiki pages.  |
| `wiki_lint`        | Run all health checks.                             |
| `wiki_index`       | Regenerate wiki/index.md.                          |
| `wiki_reindex`     | Rebuild the SQLite cache from scratch.             |
| `wiki_open`        | Open vault/page in Obsidian (CLI → URI fallback).  |
| `wiki_obsidian_status` | Report Obsidian CLI / app status.              |

The human may also invoke any of these workflows via **slash commands**
(if installed at `.claude/commands/`):

| Slash command | Triggers |
|---------------|----------|
| `/wiki-ingest <raw-file>` | The ingest workflow (§5) |
| `/wiki-ask <question>` | The query workflow (§6) |
| `/wiki-capture [summary]` | The capture workflow (§6b) |
| `/wiki-affected <raw-file>` | Recon — `wiki_affected`, no writes |
| `/wiki-status` | Vault summary via `wiki_status` |
| `/wiki-lint` | Walk through `wiki_lint` issues by priority |
| `/wiki-open [page]` | Open in Obsidian via `wiki_open` |
| `/wiki-graph <page>` | Link neighborhood via `wiki_graph` |

When a slash command fires, follow the same procedural rules in this
file. Slash commands are *just shortcuts* for the natural-language
asks; the workflows are unchanged.

---

## 5. Workflow: Ingest a new source

Triggered when the human drops a new file into `raw/` and says something
like "ingest this".

1. **Read the raw source in full.** If it's long, read it in chunks, but
   understand the whole thing before writing.
2. **Call `wiki_affected <raw-path>`.** Get the candidate list of existing
   wiki pages that probably need updates.
3. **Discuss with the human.** Surface what you see as the most important
   takeaways and ask what they want to emphasize. Don't just dump structure.
4. **Write `wiki/sources/<slug>.md`.** Use the source template. Include:
   the summary, key claims with raw-line references, entities mentioned,
   concepts touched, connections to existing wiki pages.
5. **Update affected entity and concept pages.** For each page:
   - Read the current content.
   - Add new facts with `[^src:<slug>]` citations.
   - **Never silently overwrite** an existing claim. If the new source
     contradicts the old, leave both in place and add
     `<!-- CONTRADICTION: prev-source says X, new-source says Y -->`.
   - Update the `updated:` field in frontmatter.
   - Add the new source's slug to the `sources:` list in frontmatter.
6. **Create new entity/concept pages** for significant named things that
   don't have a page yet. Use the corresponding template.
7. **Run `wiki_index`** to refresh `wiki/index.md`.
8. **Run `wiki_log_append ingest "<title>" --pages=<comma-sep-list>`** to
   record what happened.
9. **Briefly report back to the human** — which pages were created, which
   updated, any contradictions flagged, any open questions noted.

### Batch ingest (optional)

If the human says "ingest everything in `raw/`", do them one at a time in
chronological order (by raw file mtime, oldest first) so later sources can
reconcile with earlier ones. Call `wiki_log_append` after each.

---

## 6. Workflow: Answer a query

1. **Search the wiki first** with `wiki_search "<question>"`. Use a
   type filter if the question is about a specific kind of thing.
2. **Read the top 3–5 results** in full. Follow wikilinks as needed.
3. **If the query asks something that sources cover but the wiki doesn't
   synthesize**, optionally also `grep` the raw sources for the key terms.
   (The `--include-raw` flag on search does this.)
4. **Compose the answer** with citations back to both wiki pages and the
   underlying sources. Format: link to wiki pages with `[[path|alias]]`,
   cite sources with `[^src:slug]`.
5. **Offer to file the answer back** as a new page under
   `wiki/analyses/` if it's non-trivial. Valuable explorations shouldn't
   vanish into chat history.
6. **Run `wiki_log_append query "<question>"`** if you filed an analysis.

---

## 6b. Workflow: Coding session capture (second brain)

The wiki is also a **second brain for coding work**. When you help the human
write code, debug, or design something, the durable knowledge from the
session should land in the wiki — not just the code.

### At session start

Before starting any non-trivial coding task:

1. **Call `wiki_search "<task-description>"`** with 3–6 key terms.
2. **Read the top 3–5 hits.** They contain prior decisions, conventions,
   gotchas. Don't re-derive what's already documented.
3. **If you find a relevant decision page**, follow its conventions. If you
   want to deviate, say so explicitly and flag it — never silently override.

### During the session

When a non-obvious choice gets made (library pick, pattern, API shape,
config decision), call `wiki_log_append`:

```
wiki_log_append(
  kind="decision",
  title="Use Redis sorted sets for rate limiting",
  body="Rationale: O(log N) ops, natural TTL via score window."
)
```

### At session end — `wiki_capture`

At the end of every meaningful coding session, persist what was learned.
Build a JSON spec and call `wiki_capture`:

```json
{
  "session_summary": "one-sentence description of what was accomplished",
  "tool": "claude-code",
  "log_kind": "capture",
  "pages": [
    {
      "type": "decision",
      "title": "Use Redis sorted sets for rate limiting",
      "slug": "use-redis-sorted-sets-rate-limiting",
      "content": "## Decision\n\n...\n\n## Rationale\n\n...\n\n## Consequences\n\n...",
      "tags": ["redis", "rate-limiting"],
      "merge": false
    },
    {
      "type": "concept",
      "title": "API rate limiting",
      "slug": "api-rate-limiting",
      "content": "## Approach\n\n...",
      "merge": true
    }
  ]
}
```

**What belongs in capture pages:**
- ✅ Architectural decisions and *why*
- ✅ Domain concepts clarified during the session
- ✅ New entities (services, tools, APIs) encountered
- ✅ Gotchas, failure modes, edge cases discovered
- ✅ Open questions worth investigating later (`type: "analysis"`,
  `tags: ["open-question"]`)

**What does NOT belong:**
- ❌ Implementation detail that belongs in code comments
- ❌ Temporary debugging output
- ❌ Things that will change within 24 hours
- ❌ Secrets, credentials, PII

**`merge: true`** appends new content as a dated section to an existing
page. Use for entities/concepts that evolve (e.g. "API rate limiting" may
already exist — merge new facts in).

**`merge: false`** creates fresh, or overwrites. Use for new decisions and
fresh ADRs.

### After capture

Always run `wiki_lint` after a capture. Fix orphans (link new pages from
related ones) and broken links before declaring the session done.

---

## 7. Workflow: Lint

Triggered by the human asking "lint the wiki" or periodically on your own.

1. **Run `wiki_lint`.** Get the full report.
2. **Walk through each category with the human**, in this order:
   - `broken-link`: usually quick fixes (renamed pages, typos).
   - `contradiction`: these *stay* unless the human explicitly resolves.
   - `un-ingested`: raw files with no corresponding source page. Offer to
     ingest them.
   - `missing-source`: frontmatter references a source page that doesn't
     exist. Either create it or fix the reference.
   - `orphan`: pages no one links to. Sometimes fine (e.g. a new page);
     sometimes means we need cross-references added elsewhere.
   - `stale`: pages not updated since a newer source arrived. Revisit.
   - `uncited`: heuristic, false positives expected. Fix the real ones;
     note that a sentence is general knowledge if not.
3. **Don't fix everything silently.** Show the human what you're changing.
4. **Run `wiki_log_append lint`** when done, with a body summarizing what
   was touched.

---

## 8. Team-wiki specifics

This wiki is intended for business/team knowledge bases. Typical
categories:

**Entities**
- Companies (customers, vendors, competitors, partners, us)
- People (teammates, stakeholders, customer contacts, vendors)
- Products (ours, theirs)
- Teams (engineering pods, cross-functional groups)
- Projects (ongoing initiatives with a start and a finish)

**Concepts**
- Processes (how we do X)
- Policies (what we require of ourselves)
- Frameworks (models we use to think — e.g. RACI, RICE)
- Metrics (what we measure and why)
- Decisions (ADR-style, under `concepts/decisions/`)

When in doubt about whether something is an entity or a concept: if it has
a proper noun name, it's probably an entity. If it's a how-we-do-things
or a named abstraction, it's a concept.

---

## 9. Anti-patterns

Things **not** to do:

- ❌ **Silent overwrite.** Never replace an old claim with a new one without
  leaving a trail. Preserve provenance via both citations and the
  contradiction marker.
- ❌ **Uncited claims.** If you can't point to a source, you can't write it.
- ❌ **Editing raw/.** The raw layer is immutable.
- ❌ **Rewriting log.md.** Append only. If a past entry was wrong, append
  a correction.
- ❌ **Long inline URLs.** If you find yourself citing a URL repeatedly,
  make it a source page instead.
- ❌ **Mega-pages.** If a page grows past ~500 lines, split it. Prefer
  many small pages with good cross-references.
- ❌ **Renaming slugs casually.** Every rename breaks inbound links.
  Only rename if there's a strong reason, and update all backlinks in the
  same operation.
- ❌ **Skipping `wiki_log_append`.** The log is how we (and you) reconstruct
  what's been happening. Don't skip it.
- ❌ **Running off and writing 15 pages without discussing takeaways.**
  Ingest is collaborative. Talk to the human first.

---

## 10. If Obsidian is open

When the human has Obsidian installed and the official Obsidian CLI
enabled, you have a complementary toolset reachable via the shell.
Quick decision table:

| Need | Use | Why |
|------|-----|-----|
| Search vault content | `wiki_search` (MCP) | Fast, deterministic, app not required |
| Capture session output | `wiki_capture` (MCP) — pass `reveal=true` if Obsidian is running | Wiki schema + log + auto-focus in UI |
| Open / focus a page in the user's UI | `wiki_open` (MCP) | Two-tier launch (CLI → URI fallback) |
| Append a one-liner to the user's daily note | `obsidian daily:append content="..."` (shell) | Daily notes live in Obsidian, not `wiki/log.md` |
| List Obsidian's view of unresolved links | `obsidian unresolved` (shell) | Cross-check against `wiki_lint` broken-links |
| Set a frontmatter property in place on an existing file | `obsidian property:set name=... value=...` (shell) | Surgical edit; faster than a full re-capture |

Rule of thumb:

- **Read / write / lint the wiki structure** → `wiki_*` MCP tools.
- **Surface things in the user's running Obsidian UI** → `obsidian`
  shell commands.

Before reaching for `obsidian <cmd>`, check `wiki_obsidian_status` —
if `cli_available` is `false` or `app_running` is `false`, skip the
Obsidian path silently. Never error on a closed Obsidian.

---

## 11. When in doubt

Ask the human. This wiki belongs to them; your job is to be a disciplined
maintainer, not to guess at scope. The cheap path is always: *"Here's what
I'd do — want me to proceed?"*

Welcome. Go make the wiki useful.
