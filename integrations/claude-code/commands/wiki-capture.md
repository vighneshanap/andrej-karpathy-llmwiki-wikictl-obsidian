---
description: Persist this session's outputs as wiki pages — decisions, concepts, entities, analyses. Skips trivia.
argument-hint: [optional one-line summary]
---

Optional session summary: $ARGUMENTS

Reflect on the session so far and identify **durable knowledge** worth
persisting in the wiki:

**✅ Capture:**
- Architectural decisions and *why* (→ `type: decision`)
- Domain concepts clarified or introduced (→ `type: concept`)
- New entities encountered: services, libraries, APIs, teams (→ `type: entity`)
- Investigations or open questions (→ `type: analysis`,
  `tags: ["open-question"]`)
- Gotchas, edge cases, failure modes

**❌ Skip:**
- Implementation details that belong in code comments
- Tab completions, syntax questions, one-off lookups
- Temporary debugging output
- Things that'll be wrong within 24 hours
- Trivial naming/style choices

Build a `CaptureSpec` JSON:

```json
{
  "session_summary": "<one sentence>",
  "tool": "claude-code",
  "log_kind": "capture",
  "pages": [
    { "type": "...", "title": "...", "slug": "...",
      "content": "<markdown body>", "tags": [...], "merge": true }
  ]
}
```

Call `wiki_capture(spec_json=..., reveal=true)`. The `reveal=true` is a
silent no-op when Obsidian isn't running — safe to leave on.

After capture:
1. Run `wiki_lint` — fix any new orphans by adding wikilinks from
   related pages
2. Briefly report: pages created, pages updated, log entry timestamp

If nothing in this session is worth persisting, **say so** instead of
forcing a capture. Quality over quantity.
