# Concepts

Background: what a "wikictl wiki" actually is, why it's shaped the way it
is, and how the pieces fit together.

## The three-layer architecture

```
┌─────────────────────────────────────────────────────────┐
│                        CLAUDE.md                        │  ← schema/instructions
│         (how to maintain this wiki — for the LLM)       │
├─────────────────────────────────────────────────────────┤
│                       wiki/  (agent-owned)              │
│  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌────────────┐     │
│  │entities/│ │concepts/│ │sources/ │ │ analyses/  │     │
│  └─────────┘ └─────────┘ └─────────┘ └────────────┘     │
│            index.md   log.md   overview.md              │
├─────────────────────────────────────────────────────────┤
│                       raw/  (immutable)                 │
│         articles, transcripts, notes, PDFs (→md)        │
└─────────────────────────────────────────────────────────┘
```

### Layer 1: `raw/` — immutable source documents

Your curated collection of inputs. Articles, transcripts, meeting notes,
research papers, customer emails. The agent **reads** from this layer;
it never writes to it.

- **Why immutable?** Raw sources are your ground truth. If you let the
  agent "clean up" a transcript, you've lost the ability to re-check
  provenance. Bugs in the wiki can be fixed; a corrupted source can't.
- **Format**: prefer markdown. Convert other formats with `pandoc`, Obsidian
  Web Clipper, or similar.
- **Organization**: up to you. Flat is fine. Subdirectories by topic/year
  also fine. The tool doesn't care.

### Layer 2: `wiki/` — the agent's workspace

The compounding artifact. Structured, interlinked markdown files that the
agent creates and maintains. This is what you read when you want to *know
something*.

Six page types:

| Type       | Directory             | What it represents                         |
| ---------- | --------------------- | ------------------------------------------ |
| `entity`   | `wiki/entities/`      | A named thing: company, person, product.   |
| `concept`  | `wiki/concepts/`      | An abstraction: process, policy, metric.   |
| `source`   | `wiki/sources/`       | A summary of one raw source.               |
| `analysis` | `wiki/analyses/`      | A derived answer worth keeping.            |
| `index`    | `wiki/index.md`       | Auto-generated catalog of all pages.       |
| `log`      | `wiki/log.md`         | Append-only timeline of operations.        |

Plus one special page: `wiki/overview.md` (type `overview`) — the
hand-maintained narrative summary of the whole wiki.

### Layer 3: `CLAUDE.md` — the schema

This is the agent's instruction manual. It lives at the root of the wiki
and tells the LLM:

- What the wiki is structured like (the type system above).
- Conventions (wikilinks, citations, slugs).
- Workflows for ingesting, querying, linting.
- Anti-patterns to avoid.

You and the agent co-evolve this over time as you learn what your domain
needs. `wikictl init` seeds a solid default — ~400 lines of opinionated
guidance.

**Why is this a separate file, not baked into `wikictl`?** Because every
domain has different conventions. A personal journal wiki works differently
from a competitive intelligence wiki. You want the rules to live with the
wiki, version-controlled in git, not inside a pip package.

## Why this pattern?

### The compounding artifact

Classic RAG: ask a question, retrieve chunks, generate an answer, throw
everything away. The LLM rediscovers the same connections every time. Your
knowledge base doesn't get richer — just your search index does.

`wikictl`-style: ask the agent to **integrate new info into a persistent
artifact**. The synthesis already exists. The cross-references are already
there. Contradictions are already flagged. Each new source makes the wiki
more valuable, not just the index.

### The maintenance cost problem

Humans abandon wikis because maintaining them — updating cross-references,
keeping summaries current, flagging contradictions — is boring and grows
faster than the value. LLMs don't get bored. `wikictl` gives them the
primitives to do this efficiently, at near-zero cost per operation.

### Why markdown + files + git

- **Portable.** Read with any editor. Obsidian, VS Code, `less`, vim.
- **Diffable.** Git works naturally. You get version history, branches,
  and rollback for free.
- **Greppable.** You can `rg "Acme"` and get signal. No proprietary DB.
- **Inspectable.** You can eyeball what the agent wrote. Trust but verify.
- **Cheap.** No server. No subscription. No vendor lock-in.

## What `wikictl` actually does

Only deterministic data operations. No LLM calls. The agent provides the
intelligence; `wikictl` provides the plumbing.

```
Agent (Claude Code)                         wikictl
─────────────────                           ────────
"I need to ingest this."    ─────────►   wiki_affected <raw-path>
"Write summary page"        ─────────►   (agent writes file directly)
"Log the operation"         ─────────►   wiki_log_append ingest ...
"Find pages about X"        ─────────►   wiki_search "X"
"What links to this?"       ─────────►   wiki_backlinks <page>
"Is anything broken?"       ─────────►   wiki_lint
```

The agent writes markdown files directly using its own file tools (Edit,
Write). `wikictl` observes, indexes, and answers queries *about* the wiki.

## The SQLite cache

`.wiki/cache.db` stores:

- **`pages`** — one row per wiki page (path, type, title, slug, sources,
  tags, full body for BM25, mtime).
- **`links`** — edges in the link graph (source_path, target_path,
  raw_target, line number).
- **`raw_sources`** — one row per file under `raw/` (path, mtime, ingested
  flag, pointer to `sources/` page if ingested).

Invalidation is per-file by mtime. `wikictl reindex` does a full rebuild.
`wikictl watch` keeps it fresh incrementally using filesystem events.

The cache is gitignored — it's a derived artifact. Delete it and it
regenerates on next run.

## What `wikictl` is *not*

- **Not an LLM.** It never calls a model. Bring your own agent.
- **Not a web UI.** Use Obsidian, VS Code, or any markdown editor.
- **Not a vector DB.** BM25 search, intentionally. Simple, fast,
  deterministic. Embeddings may come in a v2.
- **Not a CMS.** No login, no permissions, no workflow engine. It's
  markdown files + a tiny index.
- **Not a RAG system.** No query-time retrieval over chunks. Your
  retrieval layer is the wiki itself — the agent reads `index.md`,
  searches page bodies, follows wikilinks.

## Next

- [Conventions](conventions.md) — the rules (wikilinks, citations, etc.)
- [Workflows](workflows.md) — ingest, query, lint in detail
- [Scenarios](scenarios.md) — real walkthroughs
