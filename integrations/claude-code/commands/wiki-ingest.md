---
description: Ingest a file from raw/ into the wiki — call wiki_affected, propose a plan, write the source page, update affected entities/concepts, log the operation.
argument-hint: <path-to-raw-file>
---

Ingest the source file: $ARGUMENTS

Follow the **ingest workflow** from `CLAUDE.md` exactly:

1. **Read the raw source in full.** If long, read in chunks but understand
   the whole thing before writing.
2. Call `wiki_affected("$ARGUMENTS")` to get the candidate list of existing
   pages that probably need updates.
3. **Discuss with me first.** Surface the most important takeaways and ask
   what to emphasize. Don't just dump structure.
4. Write `wiki/sources/<slug>.md` using the source template — include the
   summary, key claims with raw-line references, entities mentioned,
   concepts touched, connections to existing wiki pages.
5. Update each affected entity/concept page:
   - Read the current content
   - Add new facts with `[^src:<slug>]` citations
   - **Never silently overwrite** — flag conflicts with
     `<!-- CONTRADICTION: prev says X, new says Y -->`
   - Bump `updated:` in frontmatter
   - Add the new source slug to `sources:` in frontmatter
6. Create new entity/concept pages for significant new things.
7. Run `wiki_index` to refresh `wiki/index.md`.
8. Run `wiki_log_append` with `kind=ingest`.
9. Briefly report back: pages created, pages updated, contradictions
   flagged, open questions noted.

Don't run anything beyond step 2 until I confirm the plan.
