---
description: Quick vault health summary — page counts by type, source ingestion ratio, orphans, contradictions, stale pages.
---

Run `wiki_status` and present a concise report:

- **Total pages** (and breakdown by type: entity, concept, decision,
  source, analysis)
- **Source ingestion**: X of Y raw files ingested. If any are pending,
  list them by filename so I can decide what to ingest next.
- **Health flags**: orphan count, contradiction count, stale count.
- **Last ingest** timestamp.

Highlight anything that looks concerning (high un-ingested count, many
contradictions, stale entity pages). Don't list every issue — that's
what `/wiki-lint` is for.
