# Production playbook — LLMWiki as a RAG replacement

**A product-oriented playbook for replacing production RAG stacks with the
LLMWiki pattern across multiple clients.**

This document is a long-form design and operations guide. It assumes you
already understand `wikictl` (see [concepts.md](concepts.md)) and are now
asking the harder question: *can this replace a production RAG system — the
one serving live agents, backed by vector stores, fed by PDFs and SQL data
— and can it do it for many clients at once?*

Short answer: **yes, for a large and valuable subset of RAG use cases, with
real architectural work**. The pattern fits production better than most
teams realize, but `wikictl` as shipped is a developer tool, not a
production platform. This playbook explains the full gap and how to close
it.

It is written for product, engineering, and platform leads who are
evaluating whether to build around this pattern.

> **Looking for the multi-tool, single-developer use case** (using LLMWiki
> as a personal second brain across Cursor / Copilot / Claude Code /
> Antigravity)? That's covered in [second-brain.md](second-brain.md) and
> [vault-patterns.md](vault-patterns.md). The two use cases share the same
> wikictl primitives but have very different operational requirements —
> this playbook is about productising the pattern for many tenants;
> second-brain.md is about wiring it into your own tools.

---

## Table of contents

1. [The thesis — why replace RAG](#1-the-thesis--why-replace-rag)
2. [Where LLMWiki wins, where RAG still wins](#2-where-llmwiki-wins-where-rag-still-wins)
3. [A decision framework](#3-a-decision-framework)
4. [Reference architecture (production)](#4-reference-architecture-production)
5. [Multi-tenancy model](#5-multi-tenancy-model)
6. [Source ingestion pipelines](#6-source-ingestion-pipelines)
7. [Structured data — replacing the SQL-as-RAG pattern](#7-structured-data--replacing-the-sql-as-rag-pattern)
8. [PDF and document ingestion](#8-pdf-and-document-ingestion)
9. [The production agent loop](#9-the-production-agent-loop)
10. [Data storage model](#10-data-storage-model)
11. [API surface](#11-api-surface)
12. [Observability and QA](#12-observability-and-qa)
13. [Security, compliance, data handling](#13-security-compliance-data-handling)
14. [Access control and page-level permissions](#14-access-control-and-page-level-permissions)
15. [Migration playbook — cutting over from RAG](#15-migration-playbook--cutting-over-from-rag)
16. [Economics — when this pencils out](#16-economics--when-this-pencils-out)
17. [Product packaging](#17-product-packaging)
18. [Gap analysis — wikictl to production-grade](#18-gap-analysis--wikictl-to-production-grade)
19. [Risks and mitigations](#19-risks-and-mitigations)
20. [Rollout phases for a new client](#20-rollout-phases-for-a-new-client)
21. [Closing decision](#21-closing-decision)

---

## 1. The thesis — why replace RAG

The typical production RAG stack looks like this:

```
┌───────────┐     ┌──────────┐     ┌──────────────┐     ┌──────────┐
│  Sources  │ ──► │ Chunker  │ ──► │  Embeddings  │ ──► │ Vector   │
│ (PDFs,    │     │          │     │   (OpenAI,   │     │  Store   │
│  SQL,     │     │          │     │   Cohere,    │     │ (Pine-   │
│  emails)  │     │          │     │   Voyage)    │     │  cone,   │
└───────────┘     └──────────┘     └──────────────┘     │  pg-     │
                                                         │  vector) │
                                                         └────┬─────┘
                                                              │
                                    ┌─────────────────────────┘
                                    │ at query time
                                    ▼
                          ┌──────────────────┐
                          │  LLM prompt +    │   ──►  answer
                          │  retrieved chunks│
                          └──────────────────┘
```

The agent has no memory. Every question re-derives the answer from scratch
by retrieving chunks and synthesizing on the fly.

This works for a narrow class of problems. For most real production
workloads it fails in predictable, costly ways:

### Failure mode 1: Multi-hop synthesis

The classic RAG question: *"Summarize our relationship with Acme over the
last 12 months, including deal size trends and key stakeholder changes."*

To answer this well you need 8 sources (QBRs, contracts, emails, CRM
exports), organized by time, with stakeholder changes reconciled across
documents. RAG retrieves 5 chunks and guesses. The answer is often
plausible but wrong in specifics — a stakeholder change from two years ago
gets attributed to last quarter; a deal size is quoted from an obsolete
draft contract.

LLMWiki has already done the work: the Acme entity page is already a
timeline with citations. The query is "read this page," not "retrieve and
synthesize."

### Failure mode 2: Chunk boundaries corrupt meaning

"The customer said they would not renew unless pricing was reduced by 15%."
Chunking at 500 tokens can split this sentence across two chunks. One
chunk retrieves "the customer said they would" — the answer lands on a
factually inverted claim.

Chunking strategies (sentence boundaries, semantic chunking, recursive
chunking) reduce this but don't eliminate it. At any chunking strategy,
there are claims longer than the chunk size, and claims whose meaning
requires surrounding context that gets chopped off.

LLMWiki sidesteps the problem: the atomic unit isn't a chunk, it's a
*page*, and pages are curated so they're self-contained. Search returns
pages, not chunks, and the whole page goes into context.

### Failure mode 3: No provenance

In production, "the bot said it" is not a sufficient answer to a customer.
You need: *where did it come from, when did we learn it, is it still
true?*

RAG's answer to this is "here's the chunk, you figure it out." Even with
citation prompting, the LLM sometimes invents sources or cites the wrong
chunk. Real provenance requires a data model that tracks claim → source →
ingest time, and RAG doesn't have one.

LLMWiki has provenance built into the data model: `[^src:...]` footnotes
on every claim, `sources:` frontmatter on every page, `updated:` timestamps
that answer "when did we last refresh this?"

### Failure mode 4: Staleness you can't see

When a new source arrives, RAG indexes it. The old chunks stay. The next
query retrieves both — if you're lucky the LLM picks the newer one, if
you're unlucky it averages them, if you're unluckiest it picks the older
one.

LLMWiki surfaces this as a first-class operation. Ingest means
*integrating* the new source — updating entity pages, flagging
contradictions, bumping `updated:` timestamps. Staleness is visible in
`wikictl lint`.

### Failure mode 5: No structure for temporal data

RAG has no notion of time. "What did we know about Acme in January 2026?"
is un-answerable from a RAG index — everything is flat, retrieval-by-
similarity has no temporal filter beyond metadata tags that rarely work
well in practice.

LLMWiki's log.md, the `created:`/`updated:` frontmatter fields, and the
ability to do `git log` on any page give you a true temporal view.

### Failure mode 6: The "did we already know this?" problem

When ingesting a new source, RAG can't tell you what it contradicts. The
only way to find contradictions in a RAG corpus is to query it and hope
inconsistency shows up — reactive, not proactive.

LLMWiki flags contradictions at ingest time with `<!-- CONTRADICTION -->`
markers. They accumulate as visible, trackable items.

### Failure mode 7: Debugging is impossible

When a RAG agent gives a wrong answer in production, the investigation
goes:

1. Look at the retrieved chunks — were they right?
2. Look at the prompt — was the system message right?
3. Look at the model output — did it hallucinate?
4. ???

LLMWiki debugging:

1. Look at the page the agent read. Is the page right?
2. If no: look at the source cited. Was the extraction right?
3. If yes but the answer is wrong: the agent's query-synthesis step is the
   issue.

Each step is concrete, inspectable, and fixable.

### The thesis

**RAG treats the LLM as a synthesis engine running at query time. LLMWiki
treats the LLM as a compilation engine running at ingest time.** The
former front-loads compute onto every user interaction; the latter amortizes
it across the lifetime of the knowledge base.

For production systems where:
- Queries are repeated or related (customer support, internal knowledge
  bases, analyst workflows),
- Synthesis across multiple sources is common,
- Provenance and auditability matter,
- Sources evolve over time,

the compiled-artifact approach wins on answer quality, debuggability, and
long-term cost per query.

For production systems where:
- Every query is over a single document and never again,
- The corpus is enormous and queries are rare per document,
- Freshness is measured in seconds,

RAG is still the right tool.

Most production systems look like the first case and think they look like
the second.

---

## 2. Where LLMWiki wins, where RAG still wins

### LLMWiki wins clearly

**Customer-facing support knowledge bases.** Thousands of sources
(tickets, runbooks, docs), repeated question patterns, strong need for
provenance, synthesis across sources common.

**Internal company wikis.** Meeting notes, strategy docs, ADRs, customer
data. Multi-hop questions. Governance matters.

**Research assistants.** Papers, reports, domain literature. The evolving
thesis is the artifact.

**Compliance and audit workloads.** Every answer must cite. Every claim
must be traceable.

**Customer 360 / CRM analogues.** Per-entity pages accumulate timelines.
"Tell me about this customer" is a page read, not a query.

**Competitive intelligence.** Entity-per-competitor pages with accumulating
timelines. Analysts return to the same pages over weeks.

**Sales enablement.** Objection handlers, pricing playbooks, customer
references. All benefit from curation and stability.

**Any use case where the same question will be asked more than once.**

### RAG wins clearly

**Discovery over very large corpora where queries are rare per document.**
Document search over a million legal contracts where 99.9% are never
queried. The amortization math doesn't work for LLMWiki.

**Real-time, ephemeral data.** Log streams, alert texts, chat transcripts
where the content is seconds old and hours later nobody cares. No time to
curate.

**Pure retrieval, no synthesis.** "Find me documents containing the phrase
X." BM25 plus filters beats both approaches.

**Single-query workflows.** Ad-hoc investigations that touch a corpus
once and never again.

### Gray zone — both can work, pick based on team

**Technical documentation.** If the docs are already well-curated
(Stripe-quality), RAG works. If they're chaotic, LLMWiki's curation step
adds value.

**Codebase Q&A.** RAG works surprisingly well here because chunks align
with functions/classes. LLMWiki adds value if you need architecture
explanations that RAG can't synthesize.

**Medical/legal precedent search.** RAG for discovery, LLMWiki for the
reasoning layer on top.

**Post-meeting knowledge capture.** Both work. LLMWiki wins if meetings
reference each other; RAG wins if meetings are independent.

### The honest tradeoff

| Dimension | RAG | LLMWiki |
|--|--|--|
| Time to first answer | Minutes (index + query) | Days (bootstrap + curate) |
| Per-query cost | High (embed + retrieve + LLM) | Low (read + LLM) |
| Per-ingest cost | Low (embed) | High (agent curation) |
| Answer quality on multi-hop | Poor | Good |
| Answer quality on factual lookup | Good | Good |
| Provenance | Weak | Strong |
| Debuggability | Weak | Strong |
| Temporal reasoning | None | Built-in |
| Freshness | Seconds | Hours to days |
| Bootstrap effort | Low | High |
| Maintenance model | "it just works" | Active curation |
| Fits corpora | Any size | Bounded (10k-100k pages) |
| Works without human | Yes | Partially |

The LLMWiki numbers look worse on bootstrap and freshness — but they are
better on the *steady state* metrics that compound over a multi-year
deployment.

---

## 3. A decision framework

Before committing, walk a prospective client through this checklist. If
four or more are "yes," LLMWiki likely wins. If three or fewer, stay with
RAG or do a hybrid.

**Knowledge durability**
- [ ] Same question will be asked by multiple users, or the same user over
      time?
- [ ] Knowledge compounds — each new source makes existing answers
      richer, not just expands the index?
- [ ] Older sources remain relevant (not superseded within weeks)?

**Synthesis burden**
- [ ] Typical questions require combining 2+ sources?
- [ ] Answers benefit from structure (timelines, comparisons, lists of
      relationships)?
- [ ] Users often say "and how does that relate to X?"

**Provenance requirements**
- [ ] Wrong answers have consequences (compliance, customer-facing, legal
      exposure)?
- [ ] Users need to verify claims against original sources?
- [ ] Audit or regulatory scrutiny is plausible?

**Ingest tractability**
- [ ] New sources arrive at a human-manageable rate (not millions/day)?
- [ ] Sources are reasonably convertible to text/markdown?
- [ ] Total corpus size is bounded (< 100k pages at maturity)?

**Team capability**
- [ ] A curator role (human reviewing agent ingests) is available?
- [ ] Team can invest in schema evolution over 6-12 months?
- [ ] Client understands that setup takes weeks, not hours?

Score four-plus yeses and it's worth a pilot. Score fewer and either stay
with RAG or start with a hybrid (see §15).

---

## 4. Reference architecture (production)

A production LLMWiki platform is materially more complex than `wikictl`.
It runs many wikis for many clients, ingests continuously from automated
pipelines, exposes APIs, handles auth, and provides SLAs.

### 4.1 High-level architecture

```
                        ┌────────────────────────────┐
                        │       CONTROL PLANE        │
                        │                            │
                        │  • Tenant registry         │
                        │  • Source connector config │
                        │  • API keys / RBAC         │
                        │  • Usage metering          │
                        │  • Audit log               │
                        └────────────┬───────────────┘
                                     │
           ┌─────────────────────────┼─────────────────────────┐
           │                         │                         │
           ▼                         ▼                         ▼
   ┌──────────────┐          ┌──────────────┐          ┌──────────────┐
   │ INGEST PLANE │          │ QUERY PLANE  │          │ AGENT PLANE  │
   │              │          │              │          │              │
   │ Webhook      │          │ REST/gRPC    │          │ Curation     │
   │ receivers,   │          │ API. MCP     │          │ agents run   │
   │ pull jobs,   │          │ gateway.     │          │ here.        │
   │ PDF/SQL      │          │ BM25 search. │          │ Queued       │
   │ parsers,     │          │ Wikilink     │          │ ingest jobs. │
   │ dedup, diff. │          │ expansion.   │          │ Model calls. │
   └──────┬───────┘          └──────┬───────┘          └──────┬───────┘
          │                         │                         │
          └─────────────────────────┼─────────────────────────┘
                                    │
                                    ▼
                   ┌────────────────────────────────┐
                   │         STORAGE LAYER          │
                   │                                │
                   │ • Object store (raw/)          │
                   │   S3 / R2 / Azure Blob         │
                   │ • Git repo (wiki/) per tenant  │
                   │   GitHub / GitLab / self-host  │
                   │ • Postgres (index cache)       │
                   │   partitioned by tenant        │
                   │ • Secrets (KMS)                │
                   └────────────────────────────────┘
```

### 4.2 Component responsibilities

**Control plane**
- Tenant lifecycle (create, suspend, delete)
- Source connector configuration (credentials, schedules, filters)
- API key and service account management
- Role-based access (admin, editor, viewer, agent)
- Billing / usage metering (ingests, queries, storage)
- Cross-tenant admin operations (upgrades, migrations)

**Ingest plane**
- **Webhook receivers** — Slack/Teams/Jira/Confluence/GitHub events
- **Pull connectors** — scheduled fetches from Salesforce, HubSpot, Zendesk,
  Notion, Google Drive, Dropbox, SharePoint
- **Document processors** — PDF → markdown, DOCX → markdown, HTML →
  markdown (Docling, Marker, Unstructured.io)
- **Structured data processors** — SQL queries → markdown tables with
  metadata, dbt metadata → concept pages
- **Deduplication** — content hash, treat same-content-new-metadata as
  one source
- **Raw archive** — every ingested payload is archived to object storage
  before any processing

**Query plane**
- **REST API** — `/v1/search`, `/v1/pages/{path}`, `/v1/graph/{path}`,
  `/v1/lint`
- **MCP gateway** — exposes per-tenant MCP endpoints for client agents
- **Search** — BM25 over the wiki; fan-out search across multiple wikis
  if tenant has nested scopes
- **Citation expansion** — when an agent asks "what's the source for
  claim X?", returns source page + raw archive URL

**Agent plane**
- **Curation agents** — managed LLM workers that consume ingest jobs,
  propose wiki edits, write to git
- **Review queue** — for edits above a risk threshold, route through
  human approval before merging
- **Lint daemon** — runs `wiki_lint` on a schedule, opens PRs/tickets
  for issues

**Storage layer**
- **Object store** for `raw/` — versioned, immutable, lifecycle-policied
- **Git** for `wiki/` — branching model for review, tags for snapshots
- **Postgres** for the page+link cache — partitioned by `tenant_id`
- **KMS** for credentials and per-tenant encryption keys

### 4.3 The ingest data flow

```
  Source change event
         │
         ▼
  ┌─────────────────────┐
  │ Webhook / Poll      │
  │ receiver            │
  └──────────┬──────────┘
             │ raw payload
             ▼
  ┌─────────────────────┐
  │ Archive to S3       │
  │ raw/{tenant}/...    │
  └──────────┬──────────┘
             │ URL of archived raw
             ▼
  ┌─────────────────────┐
  │ Enqueue ingest job  │ ──►  SQS / Cloud Tasks / RabbitMQ
  └─────────────────────┘
             │
             ▼
  ┌─────────────────────┐
  │ Converter worker    │
  │ (PDF→md, HTML→md,   │
  │  SQL→md, etc.)      │
  └──────────┬──────────┘
             │ markdown
             ▼
  ┌─────────────────────┐
  │ Curation agent      │   ← model calls (Claude, GPT-4, etc.)
  │ (the "ingest"       │     wikictl_affected, wikictl_search
  │  workflow)          │     → proposed diff
  └──────────┬──────────┘
             │ proposed wiki edits (git branch)
             ▼
  ┌─────────────────────┐
  │ Review gate         │   ← approve/reject (human or auto)
  └──────────┬──────────┘
             │ merge
             ▼
  ┌─────────────────────┐
  │ Post-merge hooks    │
  │ • reindex Postgres  │
  │ • notify subscribers│
  │ • append log entry  │
  └─────────────────────┘
```

### 4.4 The query data flow

```
  Client agent / user asks a question
         │
         ▼
  ┌─────────────────────┐
  │ API / MCP           │
  │ (auth, tenant scope)│
  └──────────┬──────────┘
             │
             ▼
  ┌─────────────────────┐
  │ BM25 search         │   ← Postgres per-tenant partition
  │ (+ wikilink expand) │
  └──────────┬──────────┘
             │ candidate pages
             ▼
  ┌─────────────────────┐
  │ Read pages          │
  │ (from git cache)    │
  └──────────┬──────────┘
             │
             ▼
  ┌─────────────────────┐
  │ Client's LLM        │
  │ composes answer     │
  └──────────┬──────────┘
             │ answer with citations
             ▼
        User / agent
```

Note: in the LLMWiki model, the client runs the LLM that answers the
question. The platform serves the wiki. This is very different from RAG
platforms that bundle retrieval and generation.

---

## 5. Multi-tenancy model

Multi-tenancy done right is non-negotiable for a client-facing product.
This section is specific about how.

### 5.1 Tenant = wiki

One wiki per tenant is the base unit. A tenant may have multiple wikis
(e.g. "Engineering Wiki" and "Sales Wiki" for the same company), treated
as independent roots with possible inter-wiki links.

**Identifiers**
- `tenant_id` — opaque UUID, never reused.
- `wiki_id` — opaque UUID per wiki within a tenant.
- `path_prefix` — human-readable slug used in URLs
  (e.g. `acme-co/sales-wiki`).

Tenancy is enforced at every layer:
- Storage: object prefixes, git repos, Postgres partitions are
  all tenant-scoped.
- API: every request is authenticated and carries a tenant context; no
  cross-tenant query is possible without admin credentials.
- Agents: ingest agents run in per-tenant worker pools, with per-tenant
  model API keys if the client brings their own.

### 5.2 Isolation levels

Offer two isolation tiers:

**Shared tier (default)**
- Raw: shared S3 bucket, tenant-prefix in key.
- Wiki: monorepo on shared git server, directory-prefix per tenant.
- Postgres: shared cluster, logical partitioning by `tenant_id`.
- Agents: shared worker pool, jobs tagged with tenant.
- Ciphers: per-tenant KMS keys for envelope encryption.

Cheaper, faster to provision, suitable for mid-market.

**Dedicated tier (enterprise / regulated)**
- Raw: dedicated S3 bucket per tenant.
- Wiki: dedicated git server or dedicated repo per tenant.
- Postgres: dedicated database (or cluster) per tenant.
- Agents: dedicated worker pool, reserved capacity.
- Ciphers: BYOK (bring-your-own-key) from client's KMS.
- Deployment: optionally single-tenant VPC / self-hosted.

Pricier, slower to provision. Required for finance, healthcare, defense.

### 5.3 Per-tenant configuration

Each tenant's `.wiki/config.toml` is part of their wiki and is under their
control. Global platform config is separate and lives in the control
plane.

Per-tenant:
- Schema (CLAUDE.md variants) — regulated clients may want stricter
  citation rules.
- Ingest connectors and credentials.
- Curation model and parameters.
- Lint thresholds (stale_days, etc.).
- Review gates — which edit categories require human approval.
- Webhook subscribers for wiki events.

### 5.4 Cross-tenant features (done carefully)

Some clients will ask for cross-tenant features. Be cautious.

**Safe**: shared *schema* (CLAUDE.md templates) that clients clone into
their wiki. This is just configuration, not data.

**Safe**: platform-level learnings — "across clients, 87% of stale
pages were resolved within 2 weeks" — aggregated metrics only.

**Not safe**: cross-tenant search. Even opt-in is tricky; competitor
contamination risk. If offered, default off, require explicit per-tenant
opt-in, use strict access control.

**Not safe**: cross-tenant model fine-tuning on wiki content. GDPR
minefield. Don't.

### 5.5 Tenant lifecycle

**Provisioning** (minutes to hours, not seconds):
1. Create tenant record in control plane.
2. Allocate storage (bucket prefix / dedicated bucket).
3. Initialize wiki repo (git init + templates).
4. Run `wikictl init` equivalent into the tenant's wiki.
5. Configure source connectors (OAuth flows).
6. Optionally bootstrap from existing corpus (see §15).

**Suspension** — read-only mode, ingests paused, queries still work.

**Deletion** (GDPR):
1. Cancel outstanding ingest jobs.
2. Schedule storage deletion (with grace period).
3. Purge Postgres partition.
4. Rotate any shared keys the tenant knew.
5. Audit log the deletion.
6. 30-day hold, then hard delete.

---

## 6. Source ingestion pipelines

This is where the real engineering work lives. Every source type needs a
pipeline.

### 6.1 Connector pattern

Every connector implements three operations:

```python
class Connector(Protocol):
    def list(self, since: datetime | None) -> Iterable[SourceRef]:
        """Return source references added/changed since last poll."""

    def fetch(self, ref: SourceRef) -> RawPayload:
        """Fetch bytes + metadata for a source reference."""

    def normalize(self, payload: RawPayload) -> NormalizedSource:
        """Convert to the canonical (text + frontmatter) form."""
```

**`SourceRef`** — whatever uniquely identifies the source in the origin
system (Slack message ID, Salesforce Account ID, file URL).

**`RawPayload`** — bytes + MIME type + metadata. Archived verbatim to
object storage. This is the "raw" layer — never mutated.

**`NormalizedSource`** — markdown text + normalized metadata (title,
timestamp, author, tenant_id, connector_id, source_id). This is what the
curation agent sees.

### 6.2 Connector inventory

Start with these — they cover ~80% of client requests.

**Conversations**
- Slack (per-channel, per-thread, per-DM)
- Microsoft Teams
- Zoom / Meet / Gong / Fireflies / Granola (transcripts)
- Email (IMAP + specific gateways for G Suite / Outlook)

**Docs and files**
- Google Drive / Docs / Sheets
- OneDrive / SharePoint
- Dropbox
- Notion
- Confluence
- GitHub (wiki, issues, READMEs, specific file patterns)

**CRM / customer data**
- Salesforce (accounts, opportunities, notes)
- HubSpot
- Zendesk (tickets)
- Intercom
- Linear / Jira

**Structured data**
- Postgres / MySQL / Snowflake / BigQuery / Redshift — via parameterized
  SQL queries that emit markdown tables
- dbt — via project metadata (models, columns, descriptions)
- Looker / Tableau / Metabase — dashboard definitions and descriptions

**Files**
- S3 / GCS / Azure Blob (prefix + glob patterns)
- FTP / SFTP (scheduled)

### 6.3 Scheduling

Two modes:

**Push (webhook)** — preferred. Source system pushes events. Latency:
seconds to minutes. Requires each connector to register webhooks with
the source. Requires client OAuth scopes that allow it.

**Pull (polling)** — fallback. Scheduled job fetches deltas. Latency:
minutes to hours. Use when the source system doesn't support webhooks,
when rate limits bite, or when OAuth is narrower than webhooks require.

Every connector should implement both modes and fall back gracefully.

### 6.4 Deduplication and idempotency

Sources get re-sent. Webhooks retry. Pipelines re-run. Every ingest job
must be idempotent.

**Keys**:
- `content_hash` — SHA-256 over the raw payload. Same content = same
  source, even if metadata differs.
- `(connector_id, source_id, version)` — identity from the origin system.

**Behavior**:
- First time seen: archive raw, create `wiki/sources/{slug}.md`, run
  curation.
- Re-seen identical content: no-op, log.
- Re-seen different content, same source_id: this is a *revision*. Archive
  new raw with version bump, run curation with "source X was updated"
  context. Curation agent must decide whether this supersedes prior or
  adds.

### 6.5 Rate limiting and backpressure

High-volume connectors (Slack in a busy company, ticket streams) can
overwhelm curation agents. The agent is the slow component — it calls
models, holds conversations, etc.

**Backpressure strategy**:
- Ingest queue has tenant-level rate limits.
- If queue depth exceeds threshold, new sources go into a "batched ingest"
  mode: accumulate into daily digests, process as bulk.
- Alert the tenant when backpressure kicks in — they may need to pause
  noisy connectors.

**Priority queues**:
- `manual` — user explicitly triggered (wait <1 min)
- `interactive` — webhook from a foreground system (target <5 min)
- `background` — scheduled polls (target <1 hour)
- `bulk` — migration / backfill (target best-effort)

### 6.6 Filtering and sampling

Not everything a connector sees belongs in the wiki. Give clients control.

**Examples**:
- Slack: include only channels matching a pattern, exclude DMs by default,
  exclude bot messages.
- GitHub: include only specific repos, specific file patterns, PRs merged
  to main, README and docs/ folders.
- SQL: only queries tagged as "knowledge queries", not ad-hoc exploration.
- Email: only threads with specific labels, or participant patterns.

Filters are part of tenant configuration, stored in control plane, applied
at ingest time.

---

## 7. Structured data — replacing the SQL-as-RAG pattern

A common RAG use case: index SQL query results for the agent to retrieve.
This is usually the wrong shape. Here's how LLMWiki does it better.

### 7.1 The failure mode

Teams often put SQL results (sales dashboards, user metrics, product KPIs)
through an embedding pipeline and stuff chunks into a vector store. The
agent retrieves chunks at query time. This is strictly worse than:

- Actually querying the database at query time for live data.
- Curating a knowledge page about the *metric* with its *definition*,
  *current value*, *history*, and *owner*.

### 7.2 The LLMWiki model for SQL data

Treat metrics as **concepts** and periodic snapshots as **sources**.

**Metric definition → concept page**

```
wiki/concepts/metrics/monthly-active-users.md
```

```markdown
---
type: concept
title: Monthly Active Users (MAU)
slug: monthly-active-users
sources: [dbt-model-mau, exec-review-2026-q1]
tags: [metric, product-kpi]
owner: sarah-analytics
---

# Monthly Active Users (MAU)

## Definition
Users who performed at least one of [defined events] in the last 30
days. Implemented in `dbt/models/metrics/mau.sql`.

## Current value
2,847,000 (as of 2026-04-15)[^src:dbt-snapshot-2026-04-15]

## Historical trend
- 2026-04: 2,847,000
- 2026-03: 2,712,000 (+5.0%)
- 2026-02: 2,601,000 (+4.3%)
- 2026-01: 2,493,000 (+4.3%)

## Notable events affecting this metric
- 2026-03: Auth outage on the 14th reduced MAU signal for that
  day[^src:incident-20260314].
- 2026-02: Definition revised to exclude bot accounts[^src:metrics-rfc-2026-02].

## Related metrics
- [[concepts/metrics/daily-active-users]]
- [[concepts/metrics/retention-d30]]

## Owner
sarah-analytics@company.com
```

**Periodic snapshot → source page**

A scheduled connector runs the MAU query weekly and generates
`wiki/sources/dbt-snapshot-2026-04-15.md`:

```markdown
---
type: source
title: MAU snapshot — 2026-04-15
slug: dbt-snapshot-2026-04-15
sources: [raw/dbt-snapshots/mau-2026-04-15.csv]
tags: [dbt-snapshot, metric-snapshot]
---

# Source: MAU snapshot — 2026-04-15

## Metadata
- **Run timestamp**: 2026-04-15 00:05 UTC
- **Query**: `dbt/models/metrics/mau.sql`
- **Raw artifact**: `raw/dbt-snapshots/mau-2026-04-15.csv`

## Summary
MAU for the trailing 30 days ending 2026-04-15: 2,847,000.

## Breakdown
| Segment | MAU | Δ vs prior week |
| ------- | --- | --------------- |
| All | 2,847,000 | +42,000 |
| US | 1,820,000 | +28,000 |
| EU | 710,000 | +9,000 |
| Rest of world | 317,000 | +5,000 |

## Linked pages
- [[concepts/metrics/monthly-active-users]]
```

### 7.3 What this buys you

- "What was MAU in March?" — read the concept page's history section.
- "What changed in MAU definition?" — read the concept page's "notable
  events" section.
- "Who owns MAU?" — read the concept page's owner field.
- "What affected MAU on March 14?" — read the incident page linked from
  the concept page.
- "How is MAU defined?" — read the definition section, which points to
  the dbt SQL.

All four are one-hop reads. In a RAG setup these would require retrieving
chunks and hoping.

### 7.4 Data catalog integration

For mature data teams, the wiki *is* the data catalog:

- Every dbt model gets a concept page.
- Every dashboard gets an entity page with owners and linked metrics.
- Every metric has a concept page with definition and history.
- Data quality alerts become source pages (transient — can auto-expire).
- Business glossary terms are concepts.

This replaces separate tools (Atlan, DataHub, Alation) with a single
knowledge artifact that both humans and agents use.

### 7.5 Live queries vs snapshots

**Snapshot pattern** (described above): periodic runs, each producing a
source page. Appropriate for metrics that change slowly (MAU, ARR,
headcount).

**Live query pattern**: the agent's `wiki_search` returns metric
concept pages; the concept page contains a SQL snippet that the agent can
execute for current value if needed. The wiki isn't a cache of current
data — it's the *definition* and *context* layer. Current values come
from the database directly.

Combine both: the concept page has snapshots (weekly) + a live-query
escape hatch for when the user asks "what is it right now?"

---

## 8. PDF and document ingestion

PDFs are the other common RAG stuffing target. The LLMWiki approach is
different.

### 8.1 Conversion first

PDFs must become markdown before curation. Good tools:

- **Docling** (IBM Research) — preserves structure, tables, figures.
- **Marker** — GPU-accelerated, high-quality on research papers.
- **Unstructured.io** — broad format support, tabular extraction.
- **MinerU** — strong on Chinese/CJK, scientific papers.
- Fallback: **pandoc** (for cleaner PDFs), **Tesseract** OCR (for scans).

Pick one based on your client's document types. All of them are better
than 2020-era PyPDF2 pipelines.

### 8.2 Preserve the original

The converted markdown lives next to the original in the raw archive:

```
raw/
  reports/
    2026-04-q1-board-deck.pdf       # original, never modified
    2026-04-q1-board-deck.md        # converted
    2026-04-q1-board-deck.meta.json # conversion metadata
```

Citations in the wiki reference the markdown version but the source page's
metadata points to both. If citation precision matters (regulatory, legal),
include both the markdown line number and the PDF page number.

### 8.3 Chunking is the wrong abstraction

**Do not chunk PDFs for the wiki.** Instead:

- One source page per PDF, summarizing and citing key claims with line
  references to the converted markdown.
- If the PDF is very long (a 300-page manual), the source page can link
  to per-section source pages (`sources/manual-ch03.md`,
  `sources/manual-ch04.md`), but they are curated, not mechanically
  chunked.

### 8.4 Tables from PDFs

Tabular data in PDFs is valuable and fragile. Handle carefully:

- Conversion quality varies — validate important tables manually or with
  sampling.
- Store extracted tables as structured artifacts
  (`raw/reports/.../tables/t01.csv`) alongside the markdown.
- The source page's key claims can reference the structured table rather
  than inline text, improving agent reliability on numerical claims.

### 8.5 Figures and images

For documents where figures matter (scientific papers, architecture
diagrams):

- Convert to accessible images stored in `raw/assets/`.
- Source page references the image with descriptive alt-text generated by
  an image model during curation.
- Future: optional per-figure concept pages for heavily referenced
  diagrams (e.g. "Figure 3 from the system architecture deck").

### 8.6 Layout-sensitive PDFs

Legal contracts, patents, government filings: layout carries meaning. For
these:

- Treat the *structured extraction* as the source of truth, not a
  reconstructed markdown version.
- The source page's key claims section cites structured spans with
  precise coordinates (page, paragraph, clause number).
- Contract-specific use cases often want a specialized schema that extends
  CLAUDE.md (e.g. `type: contract-clause` pages).

---

## 9. The production agent loop

The curation agent is the component most different from anything in RAG.
It is the platform's value-add and its riskiest piece.

### 9.1 What the agent does

For each ingest job:

1. Read the normalized source.
2. Call `wiki_affected` to find likely-related pages.
3. Read those pages.
4. Propose a set of wiki edits as a git branch:
   - New source page (`wiki/sources/{slug}.md`)
   - Updates to affected entity/concept pages
   - New entity/concept pages for mentions not yet indexed
   - Contradictions flagged inline
   - Log entry appended
5. Submit the branch to the review gate.

For each query (if the platform also serves as the query engine):

1. Call `wiki_search` with the user's question.
2. Read top N pages, follow wikilinks as needed.
3. Compose an answer with citations.
4. Optionally propose an `analyses/` page.

### 9.2 Why not the user's own agent?

Two deployment models, both valid:

**Mode A — client brings the agent.** The platform exposes the wiki via
API/MCP; the client's agent does ingest and query. Platform is a data
layer. This is how `wikictl` works today.

**Mode B — platform runs the agent.** Ingest is automated; queries go
through a platform-provided agent. Higher value-add but also higher risk
surface.

Production clients often want a mix: mode B for ingest (automated
curation) and mode A for queries (their agents, their costs).

### 9.3 Model choice

Curation is expensive and quality-sensitive. Pick carefully.

**Good fit**: strong instruction-following, good at writing structured
markdown, cautious about overwriting. Claude Opus and Sonnet, GPT-4 class,
comparable.

**Bad fit**: models that fabricate, models with small context (you want to
pass entire source + affected pages), models that over-eagerly "improve"
text.

**Economics**: curation cost is bounded because a source is ingested once,
not on every query. A 20k-token source with curation touching 5 pages
might cost $0.10-$1.00 in model calls (depending on vendor). Amortize that
over months of queries against the resulting wiki.

### 9.4 Review gates

Not every edit should auto-merge. Classify edits by risk:

**Auto-merge** (low risk)
- New source page, no conflicts with existing pages.
- Non-controversial additions to existing pages (new event in timeline,
  new "Open Question" entry).
- Log appends.
- Index regeneration.

**Soft review** (async human check)
- Updates to key entity pages with material claims.
- New contradictions flagged.
- Schema-adjacent pages (CLAUDE.md, overview.md).

**Hard review** (blocking)
- Schema changes (CLAUDE.md edits, new type introductions).
- Deletions of any kind.
- Slug renames.
- Edits to pages flagged as "pinned" (e.g. company policies, compliance
  statements).

Review gates are configurable per tenant — a low-compliance SaaS might
auto-merge aggressively; a regulated client might require hard review on
anything touching finance or legal tags.

### 9.5 Error recovery

Curation fails. Models time out. Networks flap. Policies get violated.

- Every ingest job has retries with exponential backoff.
- Persistent failures go to a dead-letter queue visible in the tenant
  dashboard.
- Partial success is acceptable: if the agent wrote a source page but
  failed updating affected pages, the source page still merges (it's
  additive); affected-page updates are re-queued.
- Never leave the git repo in a broken state. Use atomic branch merges.

### 9.6 Observability of agent actions

Every agent action is logged:

- Input: the source, affected pages, search results.
- Model calls: prompts, responses (with PII redaction), token counts,
  latency, cost.
- Output: the git diff.
- Outcome: merged, rejected, errored.

This log is gold for debugging and for iterating on curation quality. It
also satisfies "what did the agent do and why" audit questions.

---

## 10. Data storage model

Storage choices matter. Here are defaults that work in production.

### 10.1 Raw layer → object storage

**Why**: immutable, cheap, versioned, works at any scale.

**Layout** (shared tier):
```
s3://platform-raw/
  tenants/
    {tenant_id}/
      {connector_id}/
        {yyyy}/{mm}/{dd}/
          {source_hash}.payload       # original bytes
          {source_hash}.meta.json     # normalized metadata
          {source_hash}.md            # converted (if applicable)
```

- Object lock / versioning enabled.
- Per-tenant encryption keys.
- Lifecycle: Glacier after 90 days; per-tenant retention policy.
- Public access: never.

### 10.2 Wiki layer → git

**Why**: markdown files belong in git. Diffing, branching, review, rollback
are free.

**Layout** (shared tier, monorepo):
```
git@platform-wiki:tenants.git
└── tenants/
    └── {tenant_id}/
        └── {wiki_id}/
            ├── CLAUDE.md
            ├── .wiki/
            ├── raw-index/      # pointer files, not content
            └── wiki/...
```

**Layout** (dedicated tier):
```
git@{client}:wiki.git
```
— a dedicated repo, possibly in the client's own VCS.

**Branching model**:
- `main` — the live wiki.
- `ingest/{job_id}` — transient branches per ingest job.
- `review/{id}` — branches awaiting human review.

**Why not just Postgres for everything?** Because git gives you a battle-
tested history model, easy human inspection (clone and browse), and
standard tooling. Replacing it with a DB-backed equivalent is a year of
work you don't need.

### 10.3 Cache layer → Postgres

**Why**: the SQLite approach `wikictl` uses doesn't scale to multi-tenant
production. You want a real database with role-based access and
horizontal partitioning.

**Schema** (per-tenant partitioned):
```sql
CREATE TABLE pages (
    tenant_id UUID NOT NULL,
    wiki_id UUID NOT NULL,
    path TEXT NOT NULL,
    type TEXT,
    title TEXT,
    slug TEXT,
    created DATE,
    updated DATE,
    sources JSONB,
    tags TEXT[],
    body TEXT,
    body_tsv tsvector,  -- for Postgres FTS as BM25 alt
    mtime TIMESTAMPTZ,
    PRIMARY KEY (tenant_id, wiki_id, path)
) PARTITION BY HASH (tenant_id);

CREATE TABLE links (
    tenant_id UUID NOT NULL,
    wiki_id UUID NOT NULL,
    source_path TEXT NOT NULL,
    target_path TEXT,
    target_raw TEXT,
    line INTEGER,
    PRIMARY KEY (tenant_id, wiki_id, source_path, target_path, target_raw, line)
) PARTITION BY HASH (tenant_id);

CREATE TABLE raw_sources (
    tenant_id UUID NOT NULL,
    wiki_id UUID NOT NULL,
    path TEXT NOT NULL,
    mtime TIMESTAMPTZ,
    ingested BOOLEAN,
    source_page TEXT,
    object_url TEXT,  -- S3 URL of the archived original
    PRIMARY KEY (tenant_id, wiki_id, path)
) PARTITION BY HASH (tenant_id);

CREATE INDEX pages_body_tsv_idx ON pages USING GIN (body_tsv);
CREATE INDEX links_target_idx ON links (tenant_id, wiki_id, target_path);
```

**Search**: Postgres full-text search covers the common case; for better
BM25 use an extension like `pg_search` or shift search to an Elastic/
OpenSearch cluster if needed.

**Invalidation**: on every git push to `main`, a post-merge hook
re-indexes affected pages into Postgres. No `reindex` scripts run in
production — it's event-driven.

### 10.4 Secrets

Source connector credentials (OAuth tokens, API keys), per-tenant
encryption keys, service keys.

- Store in a KMS (AWS KMS, GCP KMS, HashiCorp Vault).
- Per-tenant key rotation quarterly.
- Ingest workers fetch credentials just-in-time; never cache beyond job
  duration.
- Audit every secret access.

---

## 11. API surface

The platform needs a public API. Here's a reasonable starter set.

### 11.1 REST

Namespaced by tenant:

```
POST   /v1/tenants/{tenant_id}/wikis/{wiki_id}/search
GET    /v1/tenants/{tenant_id}/wikis/{wiki_id}/pages/{path}
GET    /v1/tenants/{tenant_id}/wikis/{wiki_id}/pages/{path}/backlinks
GET    /v1/tenants/{tenant_id}/wikis/{wiki_id}/pages/{path}/graph?depth=N
GET    /v1/tenants/{tenant_id}/wikis/{wiki_id}/log?since=...&tail=...
POST   /v1/tenants/{tenant_id}/wikis/{wiki_id}/log
GET    /v1/tenants/{tenant_id}/wikis/{wiki_id}/lint
GET    /v1/tenants/{tenant_id}/wikis/{wiki_id}/orphans
GET    /v1/tenants/{tenant_id}/wikis/{wiki_id}/contradictions

POST   /v1/tenants/{tenant_id}/wikis/{wiki_id}/sources      (submit new raw)
GET    /v1/tenants/{tenant_id}/wikis/{wiki_id}/ingests/{job_id}
POST   /v1/tenants/{tenant_id}/wikis/{wiki_id}/ingests/{job_id}:approve
POST   /v1/tenants/{tenant_id}/wikis/{wiki_id}/ingests/{job_id}:reject
```

### 11.2 MCP

Per-tenant MCP endpoints:

```
https://mcp.platform.example/tenants/{tenant_id}/wikis/{wiki_id}
```

The client's MCP-capable agent connects with an API key. Tools exposed
match the CLI commands in `wikictl` plus tenant-scoped ones:

```
wiki_search        wiki_affected      wiki_backlinks
wiki_orphans       wiki_graph         wiki_contradictions
wiki_uncited       wiki_log           wiki_log_append
wiki_lint          wiki_reindex
```

No `wiki_init` over public API — tenancy is controlled through the
control plane.

### 11.3 Webhooks out

Subscribers can get notified of wiki events:

- `page.created`, `page.updated`, `page.deleted`
- `contradiction.flagged`
- `ingest.completed`, `ingest.review_required`, `ingest.failed`
- `lint.regression` (new issues appeared since last clean state)

Used for: downstream integrations (post updates to Slack/Teams), external
QA pipelines, custom dashboards.

### 11.4 GraphQL or gRPC

Optional. Add if clients ask. The REST surface is sufficient for most use
cases; GraphQL shines for "give me a page plus its backlinks plus their
tags in one call" requests. gRPC shines for high-throughput agent-to-
platform communication.

### 11.5 Authentication

- **API keys** — for server-to-server calls. Per-tenant, rotatable.
- **OAuth 2.0** — for user-facing integrations (a client's web app
  serving their users).
- **mTLS** — for dedicated-tier clients who want certificate-based auth.
- **SSO/SAML** — for admin UI only.

### 11.6 Rate limits

- Per-API-key quotas (queries per minute, ingests per hour).
- Per-tenant quotas at the plan level.
- Retry-After headers with honest backoff guidance.
- Critical ops (auth flows, admin) exempt.

---

## 12. Observability and QA

This is where RAG-replacement stories usually go off the rails. The wiki
can be *wrong*. Detecting that is the platform's job.

### 12.1 The four questions

1. **Is the wiki internally consistent?** — `wiki_lint` answers this.
2. **Does the wiki agree with the raw sources?** — harder; see below.
3. **Does the wiki answer queries better than RAG did?** — eval harness.
4. **Is the agent being well-behaved?** — agent action audit.

### 12.2 Internal consistency (cheap)

Daily automated:
- `wiki_lint` across all tenants, report regressions.
- Broken links should stay at zero in healthy wikis.
- Contradiction count is allowed to grow but should not explode.
- Stale pages older than threshold N trigger alerts.

### 12.3 Wiki-vs-source agreement (expensive, essential)

The most dangerous failure mode: a wiki claim drifts from the underlying
source because curation got it wrong or a later edit corrupted it.

**Mitigation pipeline**:
- For a sampled subset of claims in the wiki, run a verification agent
  that reads the cited source and asks: "is this claim supported by this
  source?"
- Divergences go to a human review queue.
- Report per-tenant "wiki fidelity score" — target >99% supported.

This is expensive (model calls per sampled claim) but catches drift before
it poisons answers. Sample at 1% per week; that's manageable cost.

### 12.4 Query quality (replace-RAG evals)

During migration (§15) you'll run a parallel query eval: the same
questions against old RAG and new wiki, graded by human or strong model.
After migration, continue:

- Per-tenant query log (with PII redaction).
- Sample 100 queries per week, grade answers.
- Track F1 / precision / recall against golden answers where available.
- Track user feedback (thumbs up/down in the client's UI).

### 12.5 Agent audit

Every curation action is a `(model_version, prompt, response, diff,
outcome)` tuple. Store for 90 days. Query patterns:

- "Show me all ingests by model_version=X where review was rejected" —
  catches model regressions.
- "Show me all edits to pages tagged=compliance by agent" — compliance
  officer's view.
- "Show me cost per ingest trend" — finance.

### 12.6 SLA metrics

Publish these to clients:

- Ingest latency — p50/p95/p99 from source event to wiki merge.
- Query latency — p50/p95/p99 for search + page fetch.
- Availability — uptime of search and ingest planes.
- Fidelity — sampled claim-support rate.
- Agent error rate — failed ingests per 1000.

Define SLOs per tier; shared tier gets lower commitments.

### 12.7 Alerting

Obvious ones:
- Ingest queue depth.
- Curation error rate spike.
- Model API outage.
- Git push failure.
- Postgres replication lag.

Less obvious but critical:
- **Contradiction flood** — a noisy source dumped 50 contradictions; either
  the source is bad or the curation prompt regressed.
- **Slug collision spike** — agent is creating "acme-inc" while
  "acme-corp" already exists; prompt regression or bad connector mapping.
- **Orphan flood** — new pages aren't getting cross-linked. Indicates
  ingest agent is creating in isolation.

---

## 13. Security, compliance, data handling

Non-negotiable for enterprise.

### 13.1 Data classification

Tag every source with a classification:

- `public` — can be shared, summarized externally, used in aggregate
  metrics.
- `internal` — within the tenant; no external sharing.
- `confidential` — restricted within the tenant; access-controlled pages.
- `restricted` — highest tier (PII, PHI, financial); strictest handling.

Classification comes from the connector (e.g. Salesforce records have
classifications) or from tenant-defined rules (e.g. "anything from
#legal-private channel is confidential").

Classification flows through to:
- Page-level access controls (§14).
- Model usage: restricted data may not be sent to third-party LLMs;
  enforce via per-tenant routing.
- Retention: restricted data may have shorter retention.
- Audit logging: all accesses to restricted pages logged.

### 13.2 PII handling

- Detection during ingest: run a PII scanner (Presidio, AWS Comprehend,
  or an LLM-based detector) on every source.
- Redaction: optionally redact PII from source pages while preserving it
  in the raw archive (access-controlled).
- Right to erasure (GDPR): provide a `POST /v1/erasure` endpoint that:
  1. Removes any source matching the erasure request from the raw
     archive (with audit).
  2. Scans the wiki for pages citing those sources.
  3. Either: regenerates those pages without the citations (expensive),
     or removes the pages and their inbound links.
  4. Invalidates cache.

### 13.3 Encryption

- At rest: AES-256 via storage-layer encryption + per-tenant envelope
  keys.
- In transit: TLS 1.2+ everywhere; mTLS for dedicated tier.
- In use: for restricted data, consider confidential compute (TEEs) for
  agent workers. Most clients don't need this; regulated clients do.

### 13.4 Auditability

Every write action is audit-logged:

- Source ingested by connector X at time T → raw archive URL.
- Agent proposed diff D for source S at time T → git commit hash.
- Reviewer R approved/rejected diff D at time T.
- Cache updated at time T.
- Query Q at time T by principal P returned N results.
- Secret S accessed by worker W at time T.

Audit log is append-only, ship to a separate system (SIEM, CloudTrail,
etc.), retained per tenant-policy (default 2 years).

### 13.5 Compliance frameworks

- **SOC 2 Type II** — achievable with the above controls + standard
  change management. Target for mid-market.
- **ISO 27001** — overlap with SOC 2; plan for a broader ISMS.
- **HIPAA** — requires BAAs with subcontractors (model vendors), PHI
  handling rigor, dedicated tier for PHI tenants.
- **GDPR** — data subject rights (access, erasure), DPA with clients, EU
  data residency options.
- **FedRAMP** — for US public sector; significant lift, separate build.

Realistic sequencing: SOC 2 first (6-12 months), GDPR alongside (legal +
process), others as client demand appears.

### 13.6 Data residency

Clients in EU, UK, Canada, Australia will demand in-region storage. Plan
for:

- Regional deployments: `eu-west`, `us-east`, `apac-syd`, etc.
- Per-tenant region selection at provisioning; immutable after.
- No cross-region data movement except for control-plane metadata.
- Model choice per region: some models available only in specific
  regions; match routing.

### 13.7 Model-vendor posture

You're sending client data to model APIs. This is a compliance surface.

- Choose vendors with zero-retention options (Anthropic, OpenAI enterprise
  tier, Azure OpenAI, AWS Bedrock).
- Get BAAs for HIPAA clients.
- Have a fallback to self-hosted open models (Llama, Qwen) for clients
  who can't use public vendors.
- Per-tenant model selection: clients may choose which vendors are
  acceptable for their data.

---

## 14. Access control and page-level permissions

Not all wiki pages are equally shareable within a tenant.

### 14.1 The model

Access controls operate at three levels:

**Wiki-level** — who can read/write the wiki as a whole. Coarse.

**Tag-level** — pages tagged `finance` are restricted to the finance
group. Most useful level.

**Path-level** — specific paths (`wiki/concepts/decisions/soc2.md`) have
overrides.

Grants are expressed as `(principal, permission, scope)` triples:

```
("group:engineering", "read", "tag:engineering")
("user:alice@...",     "write", "wiki:*")
("group:legal",        "read", "path:wiki/concepts/decisions/")
```

### 14.2 Enforcement

- Every API call carries a principal (user, service, agent).
- The query plane filters search results to only pages the principal can
  read.
- The ingest plane respects target-page permissions: if the agent
  proposes editing a page the ingesting source can't "touch" per
  policy, the edit routes to a reviewer.
- Audit log records every denied access.

### 14.3 Source-to-page access inheritance

A source from Slack's #finance-private channel should be tagged `finance`
automatically. The connector carries source classification; ingest
policy maps source classification → page tags.

### 14.4 Sharing with external agents

If a tenant wants to let an external user query their wiki (e.g. a
customer-facing support bot):

- Create an external principal with read-only scoped to specific tags.
- Rate-limit aggressively.
- Never expose log/source metadata that could leak internal structure.
- Log every query for later review.

### 14.5 Admin operations

Admin operations (suspend tenant, restore from backup, view any tenant's
wiki) are gated behind:

- Strong auth (MFA required).
- Break-glass workflow with explicit reason logging.
- Automatic notification to the tenant when admin access occurs.

---

## 15. Migration playbook — cutting over from RAG

Most clients will not start fresh. They have a RAG system in production
today. Cutover is a multi-week project.

### 15.1 Inventory the existing RAG

Step one: catalog what the RAG actually does.

- Source connectors — which ones exist, what volume, which credentials?
- Query patterns — sample 500 recent queries, categorize them.
- Quality baseline — run the same 500 queries, score answers. This is
  your comparison target.
- User workflows — where do humans see answers? Slack bot, web app,
  agent tool?
- Critical paths — which queries are business-critical? Start by making
  sure those don't regress.

### 15.2 Bootstrap the wiki

Option A — **cold start**: initialize an empty wiki and ingest new
sources going forward. Abandons the existing corpus. Appropriate when:
- The existing corpus is low-quality.
- The client is okay losing 2-3 months of queries to warm-up time.
- Cost-sensitive migration.

Option B — **bulk backfill**: ingest the full existing corpus in bulk
via low-priority workers. Takes days to weeks at scale. Appropriate when:
- The existing corpus is the primary asset.
- Client expects day-one parity.
- Budget exists for the curation cost (significant for large corpora).

Option C — **hybrid** (recommended): bootstrap with a curated subset
(the 500 most-queried documents, the most-recent 6 months, the 100
most-important entities), then backfill the rest in background while
running in parallel. This is the balance most clients want.

### 15.3 Parallel running

For 2-8 weeks, run both stacks:

- RAG serves user queries.
- Wiki also gets queried (shadow mode) — queries mirrored, answers
  logged but not shown.
- Compare answers side-by-side in an eval dashboard.
- When wiki beats RAG on your golden set, cut over.

### 15.4 Progressive rollout

When you cut over, do it gradually:

- Week 1: 5% of queries → wiki, 95% → RAG.
- Week 2: 25% / 75%.
- Week 3: 50% / 50%.
- Week 4: 100% → wiki, RAG in standby.
- Week 6: RAG decommissioned.

Route traffic by user, by query category, or randomly. Watch error rates
and user feedback closely at each stage.

### 15.5 User communication

Users will notice the shift, especially if answer style changes.

- Pre-announce the migration.
- Explain what's different: answers will cite better, be more consistent,
  but may take slightly longer initially.
- Provide a feedback channel.
- Share early wins (multi-hop queries that used to fail).

### 15.6 The decommission

Once the wiki is serving 100% and has been stable for 4-6 weeks:

- Archive the RAG's vector store and indexes to cold storage.
- Keep for 6 months — you might need it for comparison or rollback.
- After 6 months, delete per data-retention policy.

### 15.7 Common migration pitfalls

**"We'll migrate in a weekend."** No. Minimum 6 weeks end-to-end for any
non-trivial deployment.

**"We'll bulk-curate the whole corpus on day one."** Expensive and risky.
Curate a subset, let the rest accrete as sources get touched by user
queries.

**"We'll A/B test forever."** Commit to a cutover date. A/B testing
indefinitely means your team is maintaining two systems. Set a deadline.

**"We don't need the RAG as fallback."** Keep it running as shadow for
long enough that a rollback is possible. Delete only when confidence is
high.

---

## 16. Economics — when this pencils out

Unit economics favor LLMWiki in most multi-query workloads. Here's the
math with realistic numbers.

### 16.1 Per-ingest cost

For a medium-size source (~10k tokens):

- Conversion (PDF→md): $0.001 (server-side, or free with local tools).
- Curation agent: reads source + ~5 affected pages + produces diff.
  Realistic: 40k input + 5k output tokens. At Claude Sonnet pricing,
  roughly $0.20 per ingest.
- Postgres indexing + git ops: negligible.
- Storage: $0.0001 per source/month at S3 rates.

**Rule of thumb: $0.20-$1.00 per ingest**, depending on source complexity
and model choice.

### 16.2 Per-query cost

For a typical query:

- BM25 search over the wiki: a few ms, negligible.
- Page reads (say 5 pages, ~5k tokens total): negligible I/O.
- Model answer composition: 10k input + 500 output tokens at Sonnet
  prices, roughly $0.04.

**Rule of thumb: $0.03-$0.10 per query**, dominated by the client's
answering model.

### 16.3 RAG comparison

RAG per-query:

- Embedding cost for query: $0.0001.
- Vector search: negligible (self-hosted) to $0.002 (Pinecone).
- Retrieved chunks (5 chunks × 1k tokens = 5k) + prompt + answer:
  similar to above, ~$0.04.

**RAG per-query: $0.04-$0.05.** Comparable to LLMWiki per-query.

RAG per-ingest:

- Embedding: ~$0.001 per source.

**RAG per-ingest: near-zero.**

### 16.4 Crossover analysis

LLMWiki front-loads ingestion cost. Break-even vs RAG is when:

```
N_queries × Δcost_per_query > Δcost_per_ingest
```

where:
- `Δcost_per_query` = RAG cost − LLMWiki cost. In pure dollars, they're
  near-equal. The real benefit is *answer quality* → reduced follow-up
  queries, reduced human-hours checking answers.
- `Δcost_per_ingest` = LLMWiki ingest cost − RAG ingest cost ≈ $0.50 per
  source.

If each source is queried on average 5+ times in its lifetime (which is
true for almost any knowledge-base use case), LLMWiki wins on quality at
comparable dollar cost.

### 16.5 The hidden costs of RAG

RAG has costs that don't show up on the LLM vendor invoice:

- **Prompt engineering** — teams spend weeks tuning chunking, retrieval,
  re-ranking. Recurring as models change.
- **Eval infrastructure** — detecting retrieval failures is non-trivial.
- **Re-indexing storms** — updating 10M embeddings when you change
  embedding models.
- **Human-hours verifying answers** — the bigger cost in regulated
  industries.

LLMWiki moves these costs into:
- Curation review time (a human-hour up front).
- Schema evolution (CLAUDE.md updates quarterly).

The up-front costs are more predictable and more amortizable.

### 16.6 Pricing the product

Reasonable pricing model for the platform:

- **Per-seat** for the control plane UI (admins, reviewers).
- **Per-source ingested** — metered, tiered by source size.
- **Per-query** — metered on the query plane.
- **Storage** — metered on raw archive + wiki size.
- **Dedicated tier premium** — fixed monthly, plus above.

Starting SaaS price point ballpark: $2-5k/month for a small team (5-10
seats, 10k sources, 100k queries); $20-50k/month for mid-market; six to
seven figures for enterprise with dedicated tier.

---

## 17. Product packaging

Three viable shapes. Pick based on client segment.

> **Bonus packaging tier — developer-first ("BYO-vault").** The
> [second-brain integrations](second-brain.md) (Cursor, Copilot, Claude
> Code, Antigravity) are a viable open-source / freemium tier: developers
> get the read-and-write loop, a centralised personal vault, and the
> [vault patterns](vault-patterns.md) playbook for free. Conversion to the
> paid tiers happens when teams need multi-tenant control planes, managed
> ingestion connectors, or compliance guarantees — none of which the
> personal-brain mode tries to solve.

### 17.1 SaaS (managed service)

What it is: platform runs in your cloud; clients connect via API.

Best for:
- Mid-market.
- Clients without strong compliance requirements.
- Time-to-value ≤ 2 weeks expected.

Includes:
- Control plane UI.
- Managed connectors.
- Platform-operated curation agents.
- Standard SLAs.
- Shared infrastructure.

### 17.2 Dedicated / self-hosted

What it is: platform deployed into the client's own cloud environment.

Best for:
- Regulated industries (finance, healthcare, defense).
- Clients with strict data residency requirements.
- Large clients with internal platform teams.

Includes:
- Everything above, but deployed via Terraform/Helm into client infra.
- Client holds keys.
- Client owns the data layer entirely.
- Platform team provides ongoing support and upgrades.

Pricing: license + support, higher per-seat, longer sales cycles.

### 17.3 Hybrid

What it is: control plane hosted; data plane in client's environment.

Best for:
- Clients who want managed operations but can't move data.
- European clients with residency concerns.

Pattern:
- Control plane (tenant registry, billing, admin) runs in your cloud.
- Data plane (storage, agents, APIs) deploys into client cloud via an
  installer.
- Communication is metadata-only — content never leaves client
  environment.

### 17.4 Platform features to prioritize

Regardless of packaging, these land consistently with client feedback:

- **Connector marketplace** — easy way to add new sources without
  engineering.
- **Review UI** — good PR-review interface for curation edits.
- **Eval dashboard** — side-by-side answer comparison (wiki vs RAG vs
  humans).
- **Schema marketplace** — pre-built CLAUDE.md variants for common
  industries (SaaS team, legal, healthcare).
- **Integration library** — pre-built integrations with Slack, Teams,
  ChatGPT-for-business, Copilot, Claude Enterprise.

---

## 18. Gap analysis — `wikictl` to production-grade

`wikictl` as shipped today is a developer tool. Here's what it's missing
for production multi-tenant deployment.

### 18.1 Multi-tenancy

**Missing**: everything. `wikictl` is single-tenant by design.

**Work required**:
- Add `tenant_id` throughout the data model.
- Switch SQLite → Postgres with per-tenant partitioning.
- Add authentication/authorization layer.
- Replace local-filesystem paths with object-storage and git-remote
  abstractions.

### 18.2 REST/API layer

**Missing**: only CLI and stdio MCP.

**Work required**:
- FastAPI (or similar) wrapper around `Wiki` class.
- Per-tenant MCP gateway (SSE transport).
- API key management.
- Rate limiting middleware.
- OpenAPI specification.

### 18.3 Connector framework

**Missing**: no connectors, just "drop files in `raw/`".

**Work required**:
- Connector SDK with the pattern from §6.1.
- First-party connectors for top 10 sources (Slack, Drive, Confluence,
  etc.).
- Webhook receiver infra.
- Scheduled-poll infra.
- Credential management (OAuth flows for user-based connectors).

### 18.4 Agent platform

**Missing**: relies on user running Claude Code manually.

**Work required**:
- Managed agent workers (containerized, queue-driven).
- Model routing per tenant.
- Curation prompt library (per-CLAUDE.md variant).
- Review gates and approval workflows.
- Agent action logging.

### 18.5 Scale

**Missing**: SQLite, in-memory BM25, no concurrency story.

**Work required**:
- Postgres FTS or Elasticsearch for search.
- Horizontal scaling of query workers.
- Caching layer (Redis) for hot pages.
- Git operations made async and idempotent.

### 18.6 Operations

**Missing**: no metrics, logs, tracing.

**Work required**:
- OpenTelemetry instrumentation.
- Structured logs shipped to central log store.
- Prometheus metrics + Grafana dashboards.
- Distributed tracing for ingest → curation → merge pipelines.
- Health checks and probes for k8s/ECS.

### 18.7 Security

**Missing**: no auth, no encryption, no audit.

**Work required**:
- KMS integration.
- Per-tenant encryption keys.
- Audit log pipeline.
- Secret management for connector credentials.
- Data classification + access control engine.

### 18.8 Roadmap sketch

Realistic phasing (calendar time for a focused team of 4-6):

**Months 0-3: MVP platform**
- Postgres migration.
- REST API.
- Basic auth + tenancy.
- Two connectors (Slack, GDrive).
- Managed curation agent (one prompt, one model).
- Self-serve signup + shared tier only.

**Months 3-6: enterprise readiness**
- RBAC + tag-level access control.
- Audit log + SOC 2 controls.
- Five more connectors.
- Review UI.
- SLOs / SLAs.

**Months 6-12: dedicated tier and scale**
- Self-hosted installer.
- BYOK / data residency.
- Ten more connectors.
- Eval harness + quality reporting.
- Schema marketplace.

**Months 12+: product depth**
- GDPR erasure flows.
- HIPAA support path.
- Per-tenant model fine-tuning (for curation style, not content).
- Cross-wiki federation for large clients.

---

## 19. Risks and mitigations

Be honest about what can go wrong.

### 19.1 Risk: curation drift

**Scenario**: the agent writes plausible-but-wrong content; subsequent
agents take it as ground truth; the wiki becomes increasingly wrong.

**Mitigations**:
- Fidelity sampling (§12.3).
- Every claim cites the original source, not another wiki page. Drift
  becomes inspectable.
- Human review gates on high-risk edits.
- Periodic re-curation of "critical" pages against raw sources.

### 19.2 Risk: schema sprawl

**Scenario**: each client's CLAUDE.md grows into a bespoke 2000-line
monster; maintaining curation quality across them becomes impossible.

**Mitigations**:
- Offer curated base schemas; clients extend, not rewrite.
- Linter for schema changes.
- Schema version management; breaking changes are explicit.

### 19.3 Risk: model vendor disruption

**Scenario**: model pricing changes, API deprecates, vendor suspends
account.

**Mitigations**:
- Multi-vendor routing.
- Self-hosted open-model fallback.
- Per-tenant model preferences so clients can route their way.
- Contract terms for curation-model SLA.

### 19.4 Risk: bulk ingest cost surprise

**Scenario**: a new client uploads 100k sources on day one, racks up $50k
in curation costs before the business team notices.

**Mitigations**:
- Ingest quotas at the control plane.
- Cost estimates shown before bulk-ingest triggers.
- Tiered-priority queues (bulk goes slow; critical goes fast).
- Configurable spend caps with email alerts.

### 19.5 Risk: connector breakage

**Scenario**: Slack changes an API, or Google rotates auth; ingest silently
stops for a tenant.

**Mitigations**:
- Heartbeat per connector; alert on missed heartbeats.
- Integration tests against live connectors on a cadence.
- Retry policies with visible dead-letter queues.
- Status page per tenant showing connector health.

### 19.6 Risk: legal / IP exposure

**Scenario**: a client ingests third-party content (news articles,
purchased reports) and asks the wiki to synthesize. Downstream users
think they "own" the synthesis. Copyright issue.

**Mitigations**:
- Per-source licensing metadata.
- Ingest prompt reminds agent to attribute third-party content
  distinctly.
- DMCA process in client terms.
- Legal review with clients for high-risk source types.

### 19.7 Risk: runaway orphan creation

**Scenario**: curation agent creates entity pages for every capitalized
phrase it sees; orphan count explodes; wiki becomes unusable.

**Mitigations**:
- Threshold in curation prompt ("create entity only if mentioned by name
  in 2+ sources or explicitly requested").
- Orphan alerting in lint.
- Per-tenant dashboards showing page creation rate.

### 19.8 Risk: adoption failure

**Scenario**: client signs, deploys, nobody uses it. RAG was "good enough"
and team won't change behavior.

**Mitigations**:
- Mandatory onboarding workshop: client's team ingests real sources,
  asks real questions.
- Integration into existing workflows (Slack bot, ChatGPT custom GPT).
- Success metrics baked into contracts (query volume targets).
- Quarterly business reviews.

---

## 20. Rollout phases for a new client

An opinionated standard playbook.

### Phase 0: Discovery (Week 0-1)
- Scoping call: what sources, what users, what questions.
- Compliance review: classification, residency, vendor approvals.
- Architecture call: shared or dedicated, connectors needed.
- Quote + contract.

### Phase 1: Foundations (Week 2-3)
- Provision tenant, wikis, storage, keys.
- Install first two connectors (start with highest-volume).
- Write client-specific CLAUDE.md variant with domain-specific schema.
- Bootstrap: initial hand-curated pages (20-50 entities, 10-20 concepts,
  overview.md).

### Phase 2: First ingests (Week 3-4)
- Turn on connectors in "shadow mode" — sources flow in, but curation
  is review-gated 100%.
- Human + platform team review first 200 ingests.
- Tune prompts and CLAUDE.md based on review feedback.
- Shift review gate to selective by week end.

### Phase 3: Query integration (Week 4-6)
- Connect client's agent(s) via MCP.
- Enable query access for a pilot group (5-10 users).
- Daily quality review of queries and answers.
- Ship quick iterations based on feedback.

### Phase 4: Parallel running (Week 6-10)
- If replacing RAG: shadow queries, compare answers.
- Grow pilot user base weekly.
- Publish weekly quality report.
- Train client team on the review and lint workflows.

### Phase 5: Cutover (Week 10-12)
- Progressive traffic shift as in §15.4.
- Announce cutover at each stage.
- Final deprecation of old RAG.

### Phase 6: Steady state (ongoing)
- Monthly quality reviews.
- Quarterly CLAUDE.md evolution.
- Add connectors as client adopts more sources.
- Expand to additional teams/wikis within the tenant.

---

## 21. Closing decision

You have the artifacts to make a go/no-go call. A checklist for the
executive decision:

**Build if**:
- You have at least two pilot clients with strong fit (score 4+ on §3
  framework).
- You have a team of 4-6 engineers with ML-ops, backend, and product
  sensibility.
- You have runway for 12 months minimum before needing meaningful
  revenue.
- You can hire an enterprise sales motion — RAG-replacement deals are
  6-9 month cycles.
- You can stomach a product where the "wow" moment comes after weeks of
  curation, not seconds.

**Don't build if**:
- You're chasing a near-term market opportunity and need ship-in-weeks.
- Your clients' corpora are genuinely in the billions of docs (RAG
  ecosystem is better suited).
- Your clients are individual consumers (maintenance discipline is a
  team sport).
- You don't believe in the "curated artifact" thesis. Half-conviction
  products don't close enterprise deals.

**Start narrower if**:
- A specific vertical (e.g. compliance knowledge, M&A deal rooms, legal
  precedent) looks ideal. Ship a vertical product that happens to use
  LLMWiki internally; skip the horizontal platform until the vertical
  proves the thesis.

The pattern is real. The engineering work is real. The business fit is
narrower than the hype but deeper than RAG. Pick a vertical, get two
paying pilots, and iterate.

---

## Appendix A: Reading list and prior art

- **RAG failure modes** — search Arxiv for "RAG limitations",
  "multi-hop retrieval", "chunk boundary"
- **Knowledge graphs** — the older tradition this pattern borrows from.
- **Bush, Vannevar. 1945. "As We May Think."** — original Memex vision.
- **Obsidian + Dataview** — the UI model that inspires a lot of this.
- **dbt** — the "data catalog as code" precedent.

## Appendix B: Glossary (platform-specific terms)

- **Tenant** — a client organization.
- **Wiki** — one knowledge base under a tenant.
- **Raw** — the immutable source archive (object storage).
- **Ingest** — the process of a source becoming wiki pages.
- **Curation agent** — the managed LLM worker that does ingest.
- **Review gate** — policy that decides whether an ingest merges
  automatically or waits for human approval.
- **Connector** — a component that pulls data from an external source
  into the platform.
- **Fidelity** — the rate at which wiki claims are supported by their
  cited sources (sampled).
- **CLAUDE.md** — the schema / agent-instructions file at the root of
  each wiki.

## Appendix C: When *not* to use this playbook

You do not need this document to:
- Build a personal wiki for yourself (use `wikictl` as-is).
- Build an internal tool for one team (use `wikictl` as-is, maybe add a
  Slack bot).
- Replace a RAG system at your single company (use `wikictl` as-is with
  multiple wiki roots).

You need this document to:
- Productize the pattern for external customers.
- Scale to 10+ tenants with production SLAs.
- Replace RAG across multiple clients as a business.

Use the right level of infrastructure for the scope of the problem.
