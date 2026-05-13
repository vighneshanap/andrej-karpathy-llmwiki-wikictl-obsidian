# Examples

Real page examples for every type, with annotations. These are close to
what a mature wiki looks like — feel free to copy them as templates.

- [Entity: a company](#entity-a-company)
- [Entity: a person](#entity-a-person)
- [Concept: a policy](#concept-a-policy)
- [Concept: a decision (ADR)](#concept-a-decision-adr)
- [Source: a meeting transcript](#source-a-meeting-transcript)
- [Analysis: a comparison](#analysis-a-comparison)
- [Log entries](#log-entries)
- [A full ingest, before and after](#a-full-ingest-before-and-after)
- [A coding-session capture, before and after](#a-coding-session-capture-before-and-after)

---

## Entity: a company

**File:** `wiki/entities/customers/acme-corp.md`

```markdown
---
type: entity
title: Acme Corp
slug: acme-corp
created: 2025-11-03
updated: 2026-04-16
sources:
  - acme-onboarding-2024-03
  - acme-qbr-2025-q2
  - acme-qbr-2025-q4
  - acme-q3-2026
  - acme-qbr-2026-04-15
tags: [customer, enterprise, manufacturing]
---

# Acme Corp

## Overview
Acme Corp is a mid-market manufacturing analytics company based in Chicago.
They've been a customer since March 2024 and are our second-largest
enterprise account by ARR[^src:acme-qbr-2026-04-15]. Primary use case is
real-time factory floor monitoring across 14 plants.

## Key Facts
- **Founded**: 2011[^src:acme-onboarding-2024-03]
- **HQ**: Chicago, IL
- **Industry**: Manufacturing analytics
- **Headcount (2025-Q4)**: 380[^src:acme-qbr-2025-q4]
- **Headcount (2026-Q3)**: 450[^src:acme-q3-2026]
<!-- CONTRADICTION: 380 → 450 likely reflects growth, not a data error.
     Leaving both for the record. -->
- **Contract**: 2-year renewal signed 2026-04, 18% lift[^src:acme-qbr-2026-04-15]
- **ARR**: $1.4M (post-renewal)[^src:acme-qbr-2026-04-15]

## Relationships
- Customer of: [[entities/our-company|Our Company]]
- Primary stakeholder: [[entities/people/carol-acme-cto|Carol (CTO)]]
- New stakeholder (2026-04): [[entities/people/jordan-rivera-acme|Jordan Rivera, VP Ops]]
- Uses product: [[entities/products/platform-analytics|Platform Analytics]]
- Competes with (ours): [[entities/competitors/globex-corp|Globex Corp]]

## Timeline
- 2024-03: Signed 3-year initial contract[^src:acme-onboarding-2024-03]
- 2025-Q2: Expanded to 5 more plants[^src:acme-qbr-2025-q2]
- 2025-Q4: Renewal conversation started[^src:acme-qbr-2025-q4]
- 2026-04: Renewed for 2 years at 18% lift[^src:acme-qbr-2026-04-15]
- 2026-04: Jordan Rivera joined as VP Ops[^src:acme-qbr-2026-04-15]

## Competitive exposure
Globex approached Acme with a competing proposal in early 2026. Acme
declined but it's a signal that Globex is targeting our
base[^src:acme-qbr-2026-04-15]. See [[concepts/positioning/differentiation-axes]].

## Open Questions
- What's Jordan's actual title? Transcript says "VP Ops" but LinkedIn
  says "VP of Industrial Operations".
- What was in the Globex proposal? Carol mentioned but didn't share
  details.
```

**What to notice:**

- Every non-trivial fact has a `[^src:...]` citation.
- Headcount disagreement preserved with both citations and a
  `<!-- CONTRADICTION -->` marker explaining the (benign) reconciliation.
- New stakeholder has their own wikilink to a dedicated page — they're
  important enough to track.
- "Open Questions" section is explicit — it's OK to admit what you
  don't know.
- Timeline uses dates consistently; easy to scan.
- `sources:` in frontmatter lists every source that touched this page,
  chronologically. Lets you answer "what did we know, when?".

---

## Entity: a person

**File:** `wiki/entities/people/carol-acme-cto.md`

```markdown
---
type: entity
title: Carol (Acme CTO)
slug: carol-acme-cto
created: 2024-03-15
updated: 2026-04-16
sources: [acme-onboarding-2024-03, acme-qbr-2025-q2, acme-qbr-2026-04-15]
tags: [external-stakeholder, acme, technical-buyer]
---

# Carol (Acme CTO)

> Full name withheld per Acme's privacy preference — use "Carol" in
> public-facing artifacts.

## Role
CTO at [[entities/customers/acme-corp|Acme Corp]] since 2018, pre-dating
our customer relationship[^src:acme-onboarding-2024-03].

## Our relationship
- Primary technical stakeholder for the Acme account.
- Attends every QBR.
- Decisive on technical direction; defers to CFO on budget.

## Positions we've observed
- Prefers pragmatism over bleeding-edge: rejected our v2 API beta offer
  in 2025-Q2 citing risk[^src:acme-qbr-2025-q2].
- Strong advocate for our platform internally; personally championed
  the 2026 renewal[^src:acme-qbr-2026-04-15].

## Working style notes
- Prefers written follow-ups to calls.
- Responsive to data-driven arguments; less persuaded by
  "industry trends" pitches.

## Open Questions
- Is Carol on any advisory boards we should be aware of?
```

---

## Concept: a policy

**File:** `wiki/concepts/discounting-policy.md`

```markdown
---
type: concept
title: Discounting Policy
slug: discounting-policy
created: 2025-08-01
updated: 2026-02-14
sources: [sales-playbook-2025-q3, discount-review-2026-01]
tags: [policy, sales, pricing]
---

# Discounting Policy

## Definition
Rules for how sales reps can discount enterprise deals off list
price[^src:sales-playbook-2025-q3].

## Variants
- **Rep discretion** — up to 15% off list without approval.
- **Manager approval** — 15-25% off; VP Sales or equivalent signs off.
- **Exec approval** — >25% requires CFO + VP Sales[^src:discount-review-2026-01].

## Known exceptions
- Multi-year prepay: auto-approved up to 30% if contract ≥ 3 years.
- Logo/reference deals: case-by-case, tracked separately.

## Examples
- [[entities/customers/acme-corp|Acme Corp]] got 22% off list at the
  2024 signing under "manager approval"[^src:acme-onboarding-2024-03].
- [[entities/customers/globex-corp|Globex Corp]] was quoted 35% for a
  5-year prepay (auto-approved)[^src:globex-rfp-2025-11].

## Related Concepts
- [[concepts/pricing-strategy]]
- [[concepts/decisions/renewal-playbook-2026]]

## Open Questions
- Does the 22% cap still hold, or has it crept up? Recent deals suggest
  the latter.
```

---

## Concept: a decision (ADR)

**File:** `wiki/concepts/decisions/adopt-soc2-type2.md`

```markdown
---
type: concept
title: "Decision: Adopt SOC 2 Type II audit"
slug: adopt-soc2-type2
created: 2026-04-10
updated: 2026-04-10
sources: [security-review-2026-04, board-meeting-2026-04]
tags: [decision, security, compliance]
deciders: [alice-ceo, bob-ciso, dana-cfo]
---

# Decision: Adopt SOC 2 Type II audit

## Context
We've been losing enterprise deals that require SOC 2 Type II. Two deals
slipped in Q1 2026 because we only have Type I, representing ~$800k in
lost ARR[^src:security-review-2026-04].

## Options Considered
1. **Stay on Type I.** Cheapest ($0 incremental), but keeps blocking
   enterprise sales.
2. **Pursue Type II in 2026.** $120k audit cost + ~2 FTE-months of
   engineering time. Unlocks ~$3M pipeline.
3. **Pursue ISO 27001 instead.** Broader scope, 12-18 month
   timeline, higher cost. Overkill for our current pipeline.

## Decision
Option 2: **pursue Type II in 2026**, targeting audit completion by
Q4 2026[^src:board-meeting-2026-04].

## Consequences
- +$120k audit cost in 2026 budget.
- ~2 FTE-months of engineering time (control implementation).
- Unblocks an estimated $3M pipeline.
- Creates ongoing audit overhead (annual).

## Date
2026-04-10

## Deciders
- Alice (CEO)
- Bob (CISO)
- Dana (CFO)
```

---

## Source: a meeting transcript

**File:** `wiki/sources/acme-qbr-2026-04-15.md`

```markdown
---
type: source
title: "Acme QBR — 2026-04-15"
slug: acme-qbr-2026-04-15
created: 2026-04-16
updated: 2026-04-16
sources: [raw/meetings/acme-qbr-2026-04-15.md]
tags: [acme, qbr, 2026-q2]
---

# Source: Acme QBR — 2026-04-15

## Metadata
- **Source path**: `raw/meetings/acme-qbr-2026-04-15.md`
- **Type**: Meeting transcript (Granola export)
- **Date**: 2026-04-15
- **Duration**: 47 min
- **Attendees (ours)**: Alice (PM), Bob (eng)
- **Attendees (theirs)**: Carol (CTO), Jordan Rivera (VP Ops, new)
- **Ingested**: 2026-04-16 by Claude

## Summary
QBR covering 2026-Q1 usage, renewal commitment, and stakeholder changes.
The big moves are a 2-year renewal at 18% lift and a new senior
stakeholder (Jordan Rivera). A brief mention of Globex approaching Acme
is a competitive intelligence signal.

## Key Claims
- Acme will renew for 2 years at 18% lift over current pricing (raw line 124).
- Jordan Rivera, new VP of Operations, joined as a technical-buy-in
  stakeholder (raw line 62).
- Acme headcount is now 450, up from 380 in Q4 (raw line 88).
- Globex approached Acme with a competing proposal in February; Acme
  declined (raw line 201).
- Custom SLA on migration downtime requested; deferred to follow-up
  (raw line 245).

## Entities Mentioned
- [[entities/customers/acme-corp|Acme Corp]]
- [[entities/people/carol-acme-cto|Carol]]
- [[entities/people/jordan-rivera-acme|Jordan Rivera]] (new page)
- [[entities/competitors/globex-corp|Globex Corp]]

## Concepts Touched
- [[concepts/pricing-strategy]]
- [[concepts/positioning/differentiation-axes]]
- [[concepts/decisions/renewal-playbook-2026]]

## Connections to Existing Wiki
- **Confirms** the 18% lift pattern from
  [[concepts/decisions/renewal-playbook-2026]].
- **Contradicts headcount** on
  [[entities/customers/acme-corp|Acme Corp]] (380 → 450). Flagged with
  `<!-- CONTRADICTION -->`. Likely growth, not a data issue.
- **New data** for [[entities/competitors/globex-corp|Globex Corp]]:
  Globex is actively targeting our customer base.

## Known issues with the raw source
- Granola mis-attributes two quotes around lines 170-180 (assigned to
  Alice; actually Bob). Don't trust speaker attribution in that range.
```

---

## Analysis: a comparison

**File:** `wiki/analyses/raft-vs-paxos-tradeoffs.md`

```markdown
---
type: analysis
title: Raft vs. Paxos tradeoffs
slug: raft-vs-paxos-tradeoffs
created: 2026-03-20
updated: 2026-04-01
sources: [raft-extended, paxos-made-simple, lamport-paxos-original]
tags: [consensus, distributed-systems]
---

# Raft vs. Paxos tradeoffs

## Question
I know Paxos. When I reach for Raft instead, what am I gaining and
what am I giving up?

## Short answer
Raft trades away Paxos's theoretical generality in exchange for a
clearer operational model (strong leader, append-only log). For 90%
of real systems you want Raft. For systems that need minimal latency
on the critical path or flexible quorum topologies, Paxos (specifically
Multi-Paxos or EPaxos) can pay back the complexity
cost[^src:paxos-made-simple].

## Details

### What Raft simplifies
- **Always a single leader.** Eliminates the "dueling proposers"
  scenario entirely[^src:raft-extended].
- **Log-structured.** Commits are append-only; no sparse log
  holes[^src:raft-extended].
- **Separate leader election.** Election timeout → random jitter →
  one leader emerges. No interleaving with normal operation.

### What Raft gives up
- **No concurrent proposals.** Paxos/EPaxos can have multiple
  proposers making progress on disjoint keys. Raft funnels through
  one leader.
- **Leader is the bottleneck.** High-throughput systems sometimes
  prefer leaderless/multi-leader approaches.

### Real-world signal
- etcd, Consul, CockroachDB, TiKV: all Raft.
- Google Spanner: Paxos (specifically Multi-Paxos).
- Scylla, Cassandra: gossip + quorum, not strict consensus.

## Sources
- [[sources/raft-extended]]
- [[sources/paxos-made-simple]]
- [[sources/lamport-paxos-original]]
```

---

## Log entries

**File:** `wiki/log.md` (excerpt)

```markdown
---
type: log
title: Log
slug: log
updated: 2026-04-16
---

# Log

## [2026-04-15 10:22] ingest | Acme QBR 2026-04-15
Renewal confirmed; new stakeholder Jordan Rivera.
- pages touched: entities/customers/acme-corp, entities/people/jordan-rivera-acme, entities/competitors/globex-corp, sources/acme-qbr-2026-04-15

## [2026-04-15 15:40] query | how has Acme's pricing tier evolved?
Filed as analysis.
- pages touched: analyses/acme-pricing-evolution

## [2026-04-16 09:00] lint | weekly pass
Resolved 2 broken links (typo in entities/our-product-x). Deferred 1
contradiction on acme-corp (headcount, likely benign growth).

## [2026-04-16 11:30] edit | rename "our-product-x" → "platform-analytics"
Updated 14 backlinks across entities/ and concepts/. No semantic change.
- pages touched: entities/products/platform-analytics, plus 14 backlinks

## [2026-04-16 14:00] note | offsite retreat 2026-Q2
Team offsite Apr 22-24. Expect no ingests those days.
```

Note the variety of `kind`s — they map cleanly to actions: `ingest`,
`query`, `lint`, `edit`, `note`.

---

## A full ingest, before and after

### Before the ingest

`wiki/entities/customers/acme-corp.md` excerpt:

```markdown
## Key Facts
- Headcount: 380 (as of 2025-Q4)[^src:acme-qbr-2025-q4]
- Signed 3-year contract in March 2024[^src:acme-onboarding-2024-03]

## Relationships
- Primary stakeholder: [[entities/people/carol-acme-cto|Carol (CTO)]]

## Timeline
- 2024-03: Signed[^src:acme-onboarding-2024-03]
- 2025-Q2: Expanded to 5 more plants[^src:acme-qbr-2025-q2]
```

### Raw file dropped in

`raw/meetings/acme-qbr-2026-04-15.md` — transcript with the moves
mentioned above (renewal, new exec, headcount growth, Globex mention).

### What Claude does

Reads the transcript, runs `wiki_affected`, discusses with the human,
then:

### After the ingest

`wiki/entities/customers/acme-corp.md` excerpt (diff-highlighted in
mind):

```markdown
## Key Facts
- Headcount: 380 (as of 2025-Q4)[^src:acme-qbr-2025-q4]
+ Headcount: 450 (as of 2026-Q3)[^src:acme-q3-2026]
+ <!-- CONTRADICTION: 380 → 450 likely reflects growth, not a data error.
+      Leaving both for the record. -->
- Signed 3-year contract in March 2024[^src:acme-onboarding-2024-03]
+ Renewed for 2 years at 18% lift in April 2026[^src:acme-qbr-2026-04-15]

## Relationships
- Primary stakeholder: [[entities/people/carol-acme-cto|Carol (CTO)]]
+ New stakeholder (2026-04): [[entities/people/jordan-rivera-acme|Jordan Rivera, VP Ops]]

## Timeline
- 2024-03: Signed[^src:acme-onboarding-2024-03]
- 2025-Q2: Expanded to 5 more plants[^src:acme-qbr-2025-q2]
+ 2026-04: Renewed for 2 years at 18% lift[^src:acme-qbr-2026-04-15]

+ ## Competitive exposure
+ Globex approached Acme with a competing proposal in early 2026. Acme
+ declined but it's a signal that Globex is targeting our
+ base[^src:acme-qbr-2026-04-15]. See [[concepts/positioning/differentiation-axes]].
```

**Plus:**
- Frontmatter `updated` → `2026-04-16`.
- Frontmatter `sources` list gets `acme-qbr-2026-04-15` appended.
- New page `wiki/entities/people/jordan-rivera-acme.md` created.
- New page `wiki/sources/acme-qbr-2026-04-15.md` created.
- Existing page `wiki/entities/competitors/globex-corp.md` updated with
  a new note about targeting Acme.
- `wiki/index.md` regenerated.
- `wiki/log.md` gets a new `## [2026-04-15 10:22] ingest | …` entry.

**Every new claim has a citation. No claim was silently overwritten.
Every touched page shows up in the log entry's `pages touched` list.**
That's the pattern, in one ingest.

---

## A coding-session capture, before and after

The other major write path: an AI tool (Cursor, Claude Code, Copilot, …)
finishes a coding session and `wiki_capture` persists what was learned.

### Setup — empty vault

Starting state:
```
my-wiki/
├── CLAUDE.md
├── .wiki/
├── raw/
└── wiki/
    ├── index.md
    ├── log.md
    └── overview.md
```

No pages yet beyond the seeds.

### The session

You ask Cursor:
> "Add Redis-backed rate limiting to the API. 100 req/min per user."

Forty minutes of work happens. Decisions are made:
- Redis sorted sets, scored by timestamp (gives O(log N) and natural TTL)
- 60-second sliding window
- Middleware applied at the HTTP layer, not per-route
- Rate-limit headers (`X-RateLimit-Remaining`, `Retry-After`) returned

### The capture spec Cursor produces

Cursor calls `wiki_capture` with this JSON:

```json
{
  "session_summary": "Added Redis-backed sliding-window rate limiting at HTTP middleware layer",
  "tool": "cursor",
  "log_kind": "capture",
  "pages": [
    {
      "type": "decision",
      "title": "Use Redis sorted sets for rate limiting",
      "slug": "use-redis-sorted-sets-rate-limiting",
      "content": "## Context\n\nWe need per-user rate limits with sub-millisecond overhead. Naive counters lose the sliding-window guarantee.\n\n## Decision\n\nUse Redis ZSET, member = request ID, score = timestamp. Trim entries older than the window before counting.\n\n## Rationale\n\n- O(log N) add and trim\n- Natural sliding window — no fixed buckets\n- TTL on the key prevents unbounded growth for inactive users\n\n## Consequences\n\n- One Redis round-trip per request (mitigated with Lua script)\n- Memory ~50 bytes per active user per minute",
      "tags": ["redis", "rate-limiting", "api"],
      "merge": false
    },
    {
      "type": "concept",
      "title": "API rate limiting",
      "slug": "api-rate-limiting",
      "content": "## Approach\n\nAll public API endpoints enforce a 100 req/min sliding-window limit per authenticated user.\n\nImplemented at the HTTP middleware layer (not per-route) — see [[entities/rate-limiter-middleware]].\n\n## Headers returned\n\n- `X-RateLimit-Limit: 100`\n- `X-RateLimit-Remaining: <n>`\n- `Retry-After: <seconds>` (only on 429)\n\n## Decision\n\nSee [[concepts/decisions/use-redis-sorted-sets-rate-limiting]].",
      "tags": ["api", "rate-limiting"],
      "merge": false
    },
    {
      "type": "entity",
      "title": "Rate-limiter middleware",
      "slug": "rate-limiter-middleware",
      "content": "## What it is\n\nHTTP middleware applied globally to all `/api/*` routes. Reads the authenticated user ID, calls the rate-limit check, returns 429 + headers on exceed.\n\n## Location\n\n`src/middleware/rate_limit.py`\n\n## Dependencies\n\n- Redis (for the sorted-set storage)\n- Auth middleware (must run first to populate user ID)\n\n## Failure mode\n\nIf Redis is unreachable, fail open (log + continue). Better to serve unrate-limited traffic than 5xx.",
      "tags": ["middleware", "infrastructure"],
      "merge": false
    }
  ]
}
```

### Resulting vault state

```
my-wiki/
├── wiki/
│   ├── concepts/
│   │   ├── api-rate-limiting.md            ← NEW
│   │   └── decisions/
│   │       └── use-redis-sorted-sets-rate-limiting.md   ← NEW
│   ├── entities/
│   │   └── rate-limiter-middleware.md      ← NEW
│   └── log.md                              ← entry appended
```

### File: `wiki/concepts/decisions/use-redis-sorted-sets-rate-limiting.md`

```markdown
---
type: decision
title: Use Redis sorted sets for rate limiting
slug: use-redis-sorted-sets-rate-limiting
created: 2026-05-12
updated: 2026-05-12
source-tool: cursor
tags: [redis, rate-limiting, api]
---

# Use Redis sorted sets for rate limiting

## Context

We need per-user rate limits with sub-millisecond overhead. Naive
counters lose the sliding-window guarantee.

## Decision

Use Redis ZSET, member = request ID, score = timestamp. Trim entries
older than the window before counting.

## Rationale

- O(log N) add and trim
- Natural sliding window — no fixed buckets
- TTL on the key prevents unbounded growth for inactive users

## Consequences

- One Redis round-trip per request (mitigated with Lua script)
- Memory ~50 bytes per active user per minute
```

### File: `wiki/concepts/api-rate-limiting.md`

```markdown
---
type: concept
title: API rate limiting
slug: api-rate-limiting
created: 2026-05-12
updated: 2026-05-12
source-tool: cursor
tags: [api, rate-limiting]
---

# API rate limiting

## Approach

All public API endpoints enforce a 100 req/min sliding-window limit per
authenticated user.

Implemented at the HTTP middleware layer (not per-route) — see
[[entities/rate-limiter-middleware]].

## Headers returned

- `X-RateLimit-Limit: 100`
- `X-RateLimit-Remaining: <n>`
- `Retry-After: <seconds>` (only on 429)

## Decision

See [[concepts/decisions/use-redis-sorted-sets-rate-limiting]].
```

### File: `wiki/log.md` (entry appended)

```markdown
## [2026-05-12 14:32] capture | Added Redis-backed sliding-window rate limiting at HTTP middleware layer

- tool: cursor
- pages: wiki/concepts/decisions/use-redis-sorted-sets-rate-limiting.md, wiki/concepts/api-rate-limiting.md, wiki/entities/rate-limiter-middleware.md
```

### A second session — the merge case

A week later, you add per-IP limits as a fallback for unauthenticated
endpoints. Cursor sends another `wiki_capture` — but this time with
`"merge": true` on the `api-rate-limiting` page (it already exists):

```json
{
  "type": "concept",
  "title": "API rate limiting",
  "slug": "api-rate-limiting",
  "merge": true,
  "content": "## Per-IP fallback (added 2026-05-19)\n\nUnauthenticated endpoints (e.g. `/api/public/*`) use per-IP rate limiting at 30 req/min. Same Redis ZSET approach, key prefix `ratelimit:ip:`.\n\nFalls back to per-user once auth completes."
}
```

The page becomes:

```markdown
---
type: concept
title: API rate limiting
slug: api-rate-limiting
created: 2026-05-12
updated: 2026-05-19           ← bumped
source-tool: cursor
tags: [api, rate-limiting]
---

# API rate limiting

## Approach
... (existing content unchanged) ...

## Decision
See [[concepts/decisions/use-redis-sorted-sets-rate-limiting]].

<!-- captured: 2026-05-19 -->

## Per-IP fallback (added 2026-05-19)

Unauthenticated endpoints (e.g. `/api/public/*`) use per-IP rate limiting
at 30 req/min. Same Redis ZSET approach, key prefix `ratelimit:ip:`.

Falls back to per-user once auth completes.
```

The original content is preserved. The new section is dated and clearly
marked as a later addition. The frontmatter `updated:` is bumped.

**This is the second-brain pattern in action.** Every coding session
adds permanent, structured knowledge that the next session — in any
tool — can find with `wiki_search`.

→ See [second-brain.md](second-brain.md) for the full multi-tool flow.

## Next

- [Conventions](conventions.md) — the exact formatting rules shown here
- [Workflows](workflows.md) — the procedural loop around these pages
- [CLI reference](cli-reference.md) — the operations that maintain this
