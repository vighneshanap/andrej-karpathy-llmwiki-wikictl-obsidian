# Workflows

Three loops define how you work with a `wikictl` wiki: **ingest**,
**query**, and **lint**. Each is driven by the agent (Claude Code)
using `wikictl` as its tool belt.

These workflows are also encoded in the `CLAUDE.md` that `wikictl init`
writes. This doc explains the *why*; `CLAUDE.md` is the *how* for the
agent.

---

## Ingest: adding a new source

Triggered when you drop a file into `raw/` and tell the agent "ingest
this".

### The flow

```
┌──────────────────────────────────────────────────────────────┐
│ 1. Human drops file into raw/                                │
│ 2. Human says: "ingest raw/acme-q3-2026.md"                  │
└────────┬─────────────────────────────────────────────────────┘
         │
         ▼
┌──────────────────────────────────────────────────────────────┐
│ Agent:                                                        │
│ • Reads the raw source in full                               │
│ • Calls wiki_affected  ──► which existing pages care?        │
│ • Surfaces key takeaways, asks what to emphasize             │
└────────┬─────────────────────────────────────────────────────┘
         │
         ▼
┌──────────────────────────────────────────────────────────────┐
│ Agent writes:                                                 │
│ • wiki/sources/<slug>.md         (summary + key claims)      │
│ • wiki/entities/<new>.md         (for new named things)      │
│ • wiki/concepts/<new>.md         (for new abstractions)      │
│ Agent updates:                                                │
│ • affected entity/concept pages                              │
│     - adds new facts with [^src:<slug>] citations            │
│     - flags contradictions with <!-- CONTRADICTION -->       │
│     - updates `updated:` frontmatter                         │
│     - appends new source to `sources:` frontmatter           │
└────────┬─────────────────────────────────────────────────────┘
         │
         ▼
┌──────────────────────────────────────────────────────────────┐
│ Agent finalizes:                                              │
│ • wiki_index         ──► refresh wiki/index.md               │
│ • wiki_log_append    ──► record the operation                │
│ • Brief report to human                                      │
└──────────────────────────────────────────────────────────────┘
```

### Critical rules

- **Never silently overwrite.** If the new source contradicts an old
  claim, leave both claims in place with their citations and add a
  `<!-- CONTRADICTION -->` marker. The human resolves.
- **Every new claim gets a citation.** `[^src:<slug>]` immediately after
  the claim.
- **Don't rewrite old citations.** If an existing page cites
  `acme-2025-q4`, don't replace it with `acme-q3-2026` — just add the
  new one.
- **Preserve `created:`; update `updated:`** on any page you touch.

### Batch ingest

If the human says "ingest everything in `raw/`":

1. Sort raw files chronologically (by mtime or filename date).
2. Ingest one at a time, oldest first. Later sources can reconcile
   with earlier ones.
3. `wiki_log_append ingest` after each. No mega-commits that touch 50
   pages at once — granular log entries help reconstruct history.

### What the human does during ingest

- **Watch the plan.** When the agent proposes "I'll create pages X, Y, Z
  and update A, B, C", sanity-check it before it starts writing.
- **Steer the emphasis.** "Focus on the renewal terms, skip the product
  roadmap — we already have sources for that."
- **Name new entities.** If the source mentions a new CTO "Jordan
  Rivera", decide whether Jordan gets their own entity page or just a
  mention on the Acme page.
- **Accept contradictions.** Don't pressure the agent to pick a winner
  silently — let the `<!-- CONTRADICTION -->` marker sit until you have
  time to investigate.

---

## Query: answering a question

Triggered when you ask a question about what's in the wiki.

### The flow

```
Human: "What pricing tier is Acme on?"
         │
         ▼
Agent:
  • wiki_search "Acme pricing"           ──► ranked list of pages
  • Reads top 3-5 hits in full
  • Follows wikilinks as needed
  • Optionally: wiki_search "Acme pricing" --include-raw
        to check raw sources for anything the wiki hasn't synthesized
  • Composes an answer with citations to both
        - wiki pages (via [[entities/acme-corp]] style links)
        - raw sources (via [^src:slug] in wiki/sources)
         │
         ▼
Agent: "Acme is on the enterprise tier with a 22% discount
        off list (see [[entities/acme-corp]], sourced from
        [[sources/acme-q3-2026]]). Want me to file this as an
        analysis page?"
         │
         ▼
Human: "yes"
         │
         ▼
Agent:
  • writes wiki/analyses/acme-pricing-tier.md
  • wiki_log_append query "what pricing tier is Acme on?"
```

### When to file back as an analysis

If the answer:
- Required combining info from 2+ sources.
- Would be painful to re-derive.
- Might get asked again.
- Exposes a non-obvious insight.

…file it under `wiki/analyses/`. Use the agent's offer to save it.

Don't file trivial answers ("who's the Acme CEO?") — that's already on
the entity page.

### When to *not* file back

- Answer is already on a wiki page verbatim — just cite it.
- Answer is ephemeral/time-bound ("what's the weather in Chicago?").
- The question revealed a gap — **then fix the gap**, don't cover it up
  with an analysis. E.g. if the question was "what's Acme's renewal
  date?" and we don't have it, add an "Open Questions" entry to
  `entities/acme-corp.md` and go find a source.

---

## Lint: health-checking the wiki

Triggered periodically (weekly-ish) or before big milestones (quarterly
reviews, onboarding a new teammate).

### The flow

```
Human: "lint the wiki"
         │
         ▼
Agent: wiki_lint            ──► report with categories
         │
         ▼
Agent walks through categories in this order:

  1. broken-link      ── quick fixes (renamed pages, typos)
  2. contradiction    ── stays unless human resolves
  3. un-ingested      ── raw files with no source page
                         agent offers to ingest them
  4. missing-source   ── frontmatter references a source
                         that doesn't exist; fix the ref or
                         create the source page
  5. orphan           ── pages with no inbound links
                         decide: add cross-refs, or accept
  6. stale            ── page not updated since newer source
                         revisit and update
  7. uncited          ── claim-like sentences without citations
                         heuristic; fix real ones, accept the rest

         │
         ▼
Agent: wiki_log_append lint --body="resolved N, deferred M"
```

### Triage guidance per category

**`broken-link`** — almost always trivial. Typo (`entites` → `entities`),
renamed page (update links or rename back), page deleted (decide whether
to recreate or remove links).

**`contradiction`** — intentional. Leave them until you have time to
reconcile. Each contradiction is an open question worth pondering.

**`un-ingested`** — a raw file someone dropped in but forgot to ingest.
Schedule an ingest pass.

**`missing-source`** — bug. Either the source page was deleted without
cleaning up references, or the slug was typed wrong. Fix one or the
other.

**`orphan`** — *some* orphans are fine. A brand-new entity page starts
orphaned. A decision page might live standalone. Use judgment: if the
orphan page is about something that appears on other pages, add
wikilinks from those pages. Otherwise accept.

**`stale`** — a strong hint to revisit the page. Don't just bump the
`updated:` date — actually re-read the newer source and make sure the
page reflects it.

**`uncited`** — heuristic, expect noise. Real fixes: add a citation.
Accepted noise: general knowledge sentences ("Chicago is in Illinois").
Don't spend more than 10 minutes on this category per pass.

---

## Anti-patterns across all workflows

- **Silent overwrite.** Preserved via `[^src:...]` trails and
  `<!-- CONTRADICTION -->`.
- **Skipping `wiki_log_append`.** The log is how we reconstruct what
  happened. Don't skip it.
- **Mega-pages.** If a page grows past ~500 lines, split it. Prefer
  many small pages with strong cross-references.
- **Editing `raw/`.** It's immutable. Note issues in the corresponding
  `wiki/sources/<slug>.md` page.
- **Rewriting `log.md`.** Append-only. If a past entry was wrong,
  append a correction.
- **Renaming slugs casually.** Every rename breaks inbound links. Only
  rename with strong cause, and update all backlinks in the same
  commit.

## Next

- [Scenarios](scenarios.md) — these workflows applied to concrete
  real-world use cases.
- [Examples](examples.md) — what the resulting pages look like.
