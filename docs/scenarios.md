# Scenarios

Concrete walkthroughs for four common use cases. Each shows what the
wiki looks like after a few weeks of use, and what the ingest/query
loops feel like in practice.

- [1. Team knowledge base](#1-team-knowledge-base)
- [2. Research wiki (learning a new field)](#2-research-wiki-learning-a-new-field)
- [3. Book / course companion](#3-book--course-companion)
- [4. Competitive intelligence](#4-competitive-intelligence)

Each scenario ends with a sample Claude Code session transcript.

---

## 1. Team knowledge base

**You are:** a PM or eng lead at a ~50-person SaaS company.
**You want:** an internal wiki that stays current without humans
babysitting it.

### Sources you feed in

- Meeting notes (Fireflies/Granola transcripts → markdown)
- Customer call transcripts
- Slack threads (copy-paste the important ones)
- Strategy docs, ADRs, retros
- Customer support tickets (bulk-exported and filtered)

### Shape of the wiki after 6 months

```
wiki/
├── entities/
│   ├── customers/
│   │   ├── acme-corp.md
│   │   ├── globex-corp.md
│   │   └── … (one page per significant customer)
│   ├── people/
│   │   ├── alice-pm.md           # internal teammates
│   │   ├── carol-acme-cto.md     # external stakeholders
│   │   └── …
│   ├── products/
│   │   ├── platform-analytics.md
│   │   └── migration-suite.md
│   └── teams/
│       ├── platform-team.md
│       └── customer-success.md
├── concepts/
│   ├── pricing-strategy.md
│   ├── discounting-policy.md
│   ├── escalation-process.md
│   ├── decisions/
│   │   ├── adopt-soc2-type2.md
│   │   ├── deprecate-legacy-api.md
│   │   └── renewal-playbook-2026.md
│   └── metrics/
│       ├── nps.md
│       └── churn.md
├── sources/
│   └── ~80 pages, one per meeting/doc ingested
└── analyses/
    ├── q1-customer-health-review.md
    ├── competitive-gaps-2026.md
    └── onboarding-friction-analysis.md
```

### Typical ingest session

You: *drops `raw/meetings/acme-qbr-2026-04-15.md` from Granola*

> ingest raw/meetings/acme-qbr-2026-04-15.md

**Claude:**

> Reading the transcript. It's a ~45-min QBR with Acme's CTO (Carol)
> and their VP of Ops (new — Jordan Rivera, I don't see a page for
> them).
>
> Running `wiki_affected`…
>
> Top affected pages:
> - `entities/customers/acme-corp.md` (score 8.1, entity match)
> - `concepts/pricing-strategy.md` (score 4.2)
> - `entities/people/carol-acme-cto.md` (score 3.9)
> - `concepts/decisions/renewal-playbook-2026.md` (score 2.4)
>
> Key takeaways I see:
> 1. Acme is committing to a 2-year renewal at 18% lift (was 12%)
> 2. New exec (Jordan Rivera, VP Ops) joined as a stakeholder
> 3. They're asking for a custom SLA on migration downtime
> 4. Mentioned briefly that Globex approached them with a proposal
>
> What do you want me to emphasize? The new exec seems like a big deal
> for CS; the Globex mention is a flag for competitive intel.

You: *"Emphasize Globex and the new exec. Skip the SLA details — we'll
handle that in a separate follow-up."*

**Claude** then:

1. Writes `wiki/sources/acme-qbr-2026-04-15.md` with structured summary
   and line-referenced key claims.
2. Updates `wiki/entities/customers/acme-corp.md`:
   - Adds renewal fact with citation.
   - Adds Jordan Rivera to relationships.
   - Adds a note under "Competitive exposure" section citing the Globex
     mention.
3. Creates `wiki/entities/people/jordan-rivera-acme.md`.
4. Updates `wiki/entities/customers/globex-corp.md` (competitor) with a
   note that Globex is targeting Acme.
5. Runs `wiki_index` and `wiki_log_append`.
6. Reports: 2 pages created, 4 updated, 0 contradictions, 1 open
   question filed (Jordan's actual title — transcript is ambiguous).

### Typical query

> summarize our relationship with Acme over the last 12 months

Claude runs `wiki_search`, reads the Acme page and the ~8 source pages
tied to it, composes a chronological summary, cites every claim. Offers
to file as `wiki/analyses/acme-relationship-summary-2026-q2.md`.

### Value after 6 months

- New hires onboard by reading the wiki, not by interrogating senior
  teammates.
- QBR prep takes 10 minutes instead of 2 hours.
- When someone leaves, their institutional knowledge is already
  captured.
- `wiki lint` surfaces stale pages you didn't know you had.

---

## 2. Research wiki (learning a new field)

**You are:** an engineer learning about distributed systems, a
researcher surveying a new literature, a PhD student building a lit
review.

**You want:** not just a reading list, but a synthesis that evolves as
you read.

### Sources

- Papers (PDFs → markdown via `pandoc` or a conversion script)
- Blog posts (Obsidian Web Clipper)
- Conference talks (transcripts)
- Your own reading notes

### Shape after a few months

```
wiki/
├── overview.md                  # the evolving thesis of your study
├── entities/
│   ├── authors/
│   │   ├── leslie-lamport.md
│   │   └── …
│   ├── systems/
│   │   ├── raft.md
│   │   ├── paxos.md
│   │   └── chain-replication.md
│   └── companies/
│       ├── google-spanner.md
│       └── cockroachdb.md
├── concepts/
│   ├── consensus.md
│   ├── linearizability.md
│   ├── cap-theorem.md
│   └── total-order-broadcast.md
├── sources/
│   └── ~40 paper summaries
└── analyses/
    ├── raft-vs-paxos-tradeoffs.md
    ├── why-most-systems-are-eventually-consistent.md
    └── lit-review-draft-chapter-3.md
```

### Typical ingest

You: *drops a Raft paper into `raw/`*

> ingest raw/raft-extended.md — I already know Paxos, so focus on
> what's different

**Claude** reads the paper, produces:
- `wiki/sources/raft-extended.md` with the key claims (leader election
  algorithm, log replication, safety arguments)
- Updates `wiki/concepts/consensus.md` with Raft-vs-Paxos distinctions
- Creates `wiki/entities/systems/raft.md`
- Flags one contradiction: paper claims Raft is "easier to understand
  than Paxos" — existing `wiki/concepts/consensus.md` has a note from
  a blog post arguing that's contested. Marker preserves both views.

### The payoff

After 20 papers, `wiki/overview.md` is your personal, structured
understanding of the field. `wiki/analyses/` contains exploratory
writeups. When you sit down to write your thesis chapter, you don't
start from a blank page — you start from your own evolving synthesis.

---

## 3. Book / course companion

**You are:** reading a long book (*The Lord of the Rings*, a textbook,
*Thinking Fast and Slow*) and want to internalize it deeply.

**You want:** a fan-wiki-style companion, built chapter by chapter.

### Sources

- Chapter text (copy-pasted from ebook, or OCR'd, or manually typed
  notes)
- Your own reactions/notes per chapter
- External commentary you find useful

### Shape after finishing the book

```
wiki/
├── overview.md             # the book's thesis and your take
├── entities/
│   ├── characters/
│   │   ├── frodo.md
│   │   ├── gandalf.md
│   │   └── …
│   ├── places/
│   │   ├── the-shire.md
│   │   └── mordor.md
│   └── objects/
│       └── the-one-ring.md
├── concepts/
│   ├── themes/
│   │   ├── the-corruption-of-power.md
│   │   └── friendship-as-resistance.md
│   └── plot-threads/
│       ├── fellowship-to-rivendell.md
│       └── the-return-of-the-king.md
├── sources/
│   ├── chapter-01.md
│   └── …
└── analyses/
    ├── foreshadowing-in-book-1.md
    └── why-frodo-fails-at-mount-doom.md
```

### Typical ingest

You: *drops chapter 5 into `raw/chapters/`*

> ingest raw/chapters/chapter-05.md

**Claude:**

> New characters introduced: Tom Bombadil, Goldberry.
> Plot advances: hobbits escape the Old Forest, encounter Bombadil.
> Themes strengthened: the world is older and weirder than the Shire.
>
> Proposed updates:
> - Create entities: Tom Bombadil, Goldberry, Old Forest.
> - Update `frodo.md` with the rescue event and citation.
> - Update `themes/the-corruption-of-power.md`: Bombadil is immune to
>   the Ring. This is a major data point for that theme. Flag for
>   later synthesis.
>
> Sound right?

### The payoff

When you finish the book, you have your own Tolkien Gateway. You know
it deeply because *you* directed the synthesis. Re-reading is now a
graph traversal through your own understanding.

---

## 4. Competitive intelligence

**You are:** product marketing, strategy, or founder/CEO at an early
company.

**You want:** a living map of your competitive landscape that doesn't
go stale the moment you stop looking at it.

### Sources

- Competitor press releases, earnings calls (scraped)
- Blog posts, product launches
- Pricing pages (periodic snapshots)
- Customer conversations that reference competitors
- G2/review site exports
- Analyst reports (Gartner, Forrester)

### Shape

```
wiki/
├── overview.md                # landscape summary
├── entities/
│   ├── competitors/
│   │   ├── big-incumbent.md
│   │   ├── fast-follower.md
│   │   └── adjacent-player.md
│   └── people/
│       ├── incumbent-ceo.md
│       └── fast-follower-head-of-product.md
├── concepts/
│   ├── positioning/
│   │   ├── their-pitch.md
│   │   ├── our-pitch.md
│   │   └── differentiation-axes.md
│   ├── pricing-models.md
│   └── go-to-market-motions.md
├── sources/
│   └── ~60 sources
└── analyses/
    ├── q2-2026-landscape-review.md
    ├── how-big-incumbent-won-the-last-3-rfps.md
    └── pricing-convergence-trends.md
```

### Ingest pattern

Whenever a competitor does something — launches a feature, changes
pricing, hires a senior leader, mentions strategy in an earnings call —
you drop the source in `raw/` and ingest it. The competitor's entity
page accumulates a dated timeline, citations to each move.

### Typical query

> what's Big Incumbent's pricing stance trending toward over the
> last 4 quarters?

Claude searches pricing-related sources across quarters, reads
`entities/competitors/big-incumbent.md`, and builds a quarterly
summary. Offers to file as
`analyses/big-incumbent-pricing-trend-2026.md`.

### The payoff

Your sales team actually uses the wiki because it stays current.
Objection handling docs aren't stale. When analyst week comes, prep is
fast.

---

## Cross-scenario patterns

A few things that show up in all four scenarios:

- **The overview page is the highest-leverage page.** It's your
  evolving thesis. Update it every ~10-20 ingests.
- **Analysis pages are where the unique value compounds.** Sources can
  be regenerated; analyses are synthesis you won't easily redo.
- **Decisions under `concepts/decisions/`** (ADR format) are invaluable
  for teams. Every "we picked X over Y" conversation should end with
  an ADR.
- **Lint weekly.** Once things drift, they drift fast.
- **Keep `CLAUDE.md` updated.** When you notice a workflow issue
  ("Claude keeps creating duplicate people pages"), fix it in
  `CLAUDE.md`. That's how the system learns from you.

## Next

- [Examples](examples.md) — see actual page contents for each type.
- [Workflows](workflows.md) — the mechanics behind the scenarios.
