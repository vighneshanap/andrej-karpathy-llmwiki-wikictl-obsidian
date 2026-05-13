---
description: Reconnaissance — show wiki pages likely to need updates if a new raw source is ingested. Doesn't write anything.
argument-hint: <path-to-raw-file>
---

Run `wiki_affected("$ARGUMENTS")` and present the results:

For each affected page show:
- Path and title
- Score / reason (BM25 match, entity slug match, or both)
- A one-line guess at *what* in this source might affect it

This is **reconnaissance only** — do not modify anything yet. Suggest
which pages would likely need updating if `/wiki-ingest $ARGUMENTS` were
run, and flag any that might surface contradictions with the current
content.

If there are no affected pages, say so plainly. That usually means the
source covers genuinely new ground (in which case ingestion will
mainly create new pages, not update existing ones).
