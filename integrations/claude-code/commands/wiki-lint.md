---
description: Run all wiki health checks and walk through what needs fixing, in priority order.
---

Run `wiki_lint`. Walk through the issues in this priority order — don't
skip categories:

1. **`broken-link`** — wikilinks that don't resolve to any page. These
   silently break navigation. Highest priority.
2. **`contradiction`** — `<!-- CONTRADICTION -->` markers. Surface them;
   ask me which version to keep.
3. **`un-ingested`** — files in `raw/` with no corresponding source
   page. Mention them by filename so I can decide what to do.
4. **`orphan`** — pages with zero inbound links. Often indicates a
   missing cross-reference. Suggest where each orphan probably belongs.
5. **`stale`** — entity/concept pages older than a referenced source.
   Worth a re-read pass.
6. **`uncited`** — claim-shaped sentences without nearby citations.
   Heuristic — false positives expected. Just note them.

For each category:
- Show the count and a few examples
- Propose fixes (don't auto-apply unless I say go)
- If a fix needs cross-page edits, plan them first

A clean lint is normal occasionally — say so plainly when there's
nothing to fix.
