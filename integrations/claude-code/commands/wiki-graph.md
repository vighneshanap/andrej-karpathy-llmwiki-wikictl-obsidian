---
description: Show the local link neighborhood of a wiki page — outbound, inbound, and any orphan / hub patterns.
argument-hint: <page-slug-or-path> [depth]
---

Page: $ARGUMENTS

1. Call `wiki_graph(page="<slug-or-path-from-arg>", depth=<arg-depth-or-1>)`.
2. Present the neighborhood:
   - **The page itself**: title, type
   - **Outbound** (what this page references): list with one-line
     descriptions if you have them
   - **Inbound** (what references this page): list with the source page
     and the line number from `wiki_backlinks`
3. Highlight patterns:
   - **Orphan** (no inbound) → suggest where it should be linked from
   - **Hub** (many inbound) → note it's a high-traffic page; quality
     here matters
   - **Dead-end** (no outbound) → maybe it should reference related
     decisions or sources

If `$ARGUMENTS` includes a depth (e.g. `auth-architecture 2`), use that;
default to depth 1.

This is read-only — don't modify anything. Suggest follow-ups (e.g.
"`/wiki-ask` would tell you what's known about X") if the user might
want to dig further.
