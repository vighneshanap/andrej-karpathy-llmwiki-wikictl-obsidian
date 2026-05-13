# Conventions

The rules of the road. These are enforced by `wikictl lint` and
documented in the `CLAUDE.md` that `wikictl init` writes.

## Frontmatter (required on every page)

Every wiki page starts with YAML frontmatter:

```yaml
---
type: entity | concept | source | analysis | index | log | overview
title: Page Title
slug: page-title
created: 2026-04-16
updated: 2026-04-16
sources: [source-slug-1, source-slug-2]
tags: [tag1, tag2]
---
```

Required fields: `type`, `title`, `slug`.
Recommended: `created`, `updated`, `sources`, `tags`.

For `type: source`, the `sources` field should point to the raw file
(e.g. `sources: [raw/acme-q3-2026.md]`) — this is how `wikictl` knows a
raw source has been ingested.

## Wikilinks

Obsidian-style, always:

```markdown
[[entities/acme-corp|Acme Corp]]      ← target | alias
[[concepts/pricing-strategy]]          ← no alias, uses the slug/filename
```

Rules:

- The target is the page path **without** the `wiki/` prefix and
  **without** the `.md` suffix.
- The alias (after `|`) is the display text. Use it when the slug isn't
  human-friendly.
- No leading slash. No relative paths like `../`.

Anti-patterns:

```markdown
[[wiki/entities/acme-corp]]        ← don't include `wiki/` prefix
[[entities/acme-corp.md]]          ← don't include `.md`
[../entities/acme-corp]            ← this is a plain markdown link, not a wikilink
```

`wikictl reindex` resolves every wikilink to a concrete path. Unresolved
ones show up in `wikictl lint` as `broken-link` issues.

### Fragments — heading anchors and block references

Obsidian users can append `#section` heading anchors and `^block-id`
block references to wikilinks:

```markdown
[[concepts/auth#mfa-flow]]            ← jump to the "MFA flow" heading
[[concepts/auth^block-abc123]]        ← jump to a specific block
```

wikictl preserves both forms losslessly. The link target (for path
resolution) is `concepts/auth`; the fragment is captured separately
on the parsed `WikiLink` and stays intact on disk through
`wikictl reindex`. Use them freely if you author in Obsidian.

## Source citations

Footnote-style, inline, immediately after the claim:

```markdown
Revenue grew 24% YoY to $312M[^src:acme-q3-2026].
```

Rules:

- The slug after `[^src:` must match a `wiki/sources/<slug>.md` page.
- One citation per claim is enough. Multiple citations are fine:
  `…as both sources confirm[^src:a][^src:b].`
- Place the citation **adjacent** to the claim. `wikictl uncited` looks
  for citations within ±5 lines of each claim-like sentence.

You do **not** need to write a footnote definition at the bottom of the
page (like real markdown footnotes). The `[^src:slug]` is self-resolving
via the sources directory.

## Contradictions

When a new source disagrees with an existing claim, **don't silently
overwrite**. Leave both claims in place and flag the contradiction with an
HTML comment:

```markdown
- Headcount: 380 (as of 2025-Q4)[^src:acme-2025-q4]
- Headcount: 450 (as of 2026-Q3)[^src:acme-q3-2026]
<!-- CONTRADICTION: earlier source says 380, recent says 450; could just be growth -->
```

Rules:

- The marker must be `<!-- CONTRADICTION` (case-insensitive, but be
  consistent). Anything after `CONTRADICTION` in the comment is free-form
  context.
- Place it on the line immediately below the conflicting claims.
- `wikictl contradictions` lists all of them.
- The human resolves — either reconciles the facts, deletes the old claim,
  or leaves the marker in place as a known issue.

## Slugs

- `kebab-case`, ASCII only: `acme-corp`, `pricing-strategy`,
  `adopt-soc2-type2`.
- Unique **within the type directory**: two entities can't share
  `acme-corp`, but an entity and a concept could theoretically have the
  same slug (though best avoided).
- **Stable.** Once a slug is used, don't rename casually — every inbound
  wikilink breaks. If you must rename, update all backlinks in the same
  commit. `wikictl backlinks <old-slug>` is your friend.

## Log entry format

Strict format, grep-friendly:

```markdown
## [2026-04-16 14:30] ingest | Acme Q3 Earnings Call
Optional summary line.
- pages touched: entities/acme-corp, concepts/pricing-strategy, sources/acme-q3-2026
```

The header **must** match this regex:

```
^## \[\d{4}-\d{2}-\d{2} \d{2}:\d{2}\] \w[\w-]* \| .+$
```

`wikictl log-append` generates the header correctly. If you write log
entries by hand, mimic this format exactly. The parser is strict — a
malformed header is skipped.

Common kinds:

| Kind      | When                                                |
| --------- | --------------------------------------------------- |
| `ingest`  | A raw source was read and integrated.               |
| `query`   | A non-trivial query was run and filed as analysis.  |
| `lint`    | A lint pass was completed.                          |
| `edit`    | Pages were edited outside the normal ingest flow.   |
| `note`    | Freeform marker (e.g. "offsite retreat, TBD").      |

## Citations on every claim

**Every non-trivial claim in a wiki page must cite a source.** Uncited
claims are flagged by `wikictl lint`.

The heuristic catches sentences that:
- Are ≥ 20 characters.
- Contain a number, a proper noun, or a strong assertion (`always`,
  `never`, `first`, `only`, …).
- Have no `[^src:...]` within ±5 lines.

If you genuinely have a general-knowledge claim with no source — e.g.
"Chicago is in Illinois" — either:

1. Add a source that attests it, or
2. Accept the lint warning, or
3. Soften the claim so it isn't claim-like ("generally speaking…").

## Never edit `raw/`

The raw layer is **immutable**. If a raw file has a typo, a missing
speaker attribution, or a wrong date:

- Note the issue in the corresponding `wiki/sources/<slug>.md` page
  under a "Corrections" or "Known issues" section.
- Leave the raw file unchanged.

Mutating `raw/` destroys provenance and breaks the trust relationship
between wiki claims and their sources.

## Summary table

| Element           | Format                                   | Enforced by                |
| ----------------- | ---------------------------------------- | -------------------------- |
| Wikilink          | `[[path\|alias]]`                        | `wikictl lint` (broken)    |
| Citation          | `[^src:slug]`                            | `wikictl uncited`          |
| Contradiction     | `<!-- CONTRADICTION: … -->`              | `wikictl contradictions`   |
| Slug              | `kebab-case`, ASCII, unique              | convention only            |
| Log header        | `## [YYYY-MM-DD HH:MM] kind \| title`    | `wikictl log` parser       |
| Frontmatter       | YAML with `type`/`title`/`slug`          | `wikictl reindex`          |
| Raw immutability  | N/A                                      | human discipline           |

## Next

- [CLI reference](cli-reference.md)
- [Examples](examples.md) — see each convention in action
