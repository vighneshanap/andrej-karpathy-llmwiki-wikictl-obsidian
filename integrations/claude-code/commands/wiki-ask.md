---
description: Ask a question against the wiki — search, read top hits, answer with citations, optionally file the answer under wiki/analyses/.
argument-hint: <question>
---

Question: $ARGUMENTS

Follow the **query workflow** from `CLAUDE.md`:

1. Call `wiki_search("$ARGUMENTS", limit=8)`. Use a `type` filter if the
   question is clearly about one kind of thing (e.g. `type="entity"` for
   "what is X").
2. **Read the top 3-5 results in full.** Follow wikilinks where useful.
3. If the question asks something the wiki should know but doesn't
   synthesize, also search raw sources via
   `wiki_search("$ARGUMENTS", include_raw=true)` and read the matching
   raw files.
4. **Compose the answer** with:
   - `[[path|alias]]` wikilinks to relevant wiki pages
   - `[^src:slug]` citations to the underlying raw sources
5. If this answer is non-trivial and someone might ask it again, **offer
   to file it** under `wiki/analyses/`. Don't auto-file — ask first.
6. If you do file an analysis page, call `wiki_log_append` with
   `kind=query`.

Be honest about gaps: if the wiki doesn't actually know something, say
so rather than synthesizing plausible-sounding content.
