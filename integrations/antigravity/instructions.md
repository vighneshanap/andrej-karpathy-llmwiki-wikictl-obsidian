# LLMWiki second brain — Antigravity agent instructions

<!-- Copy the relevant sections into your Antigravity agent instructions /
     system prompt. Antigravity reads agent instructions similarly to
     Cursor rules and Claude Code's CLAUDE.md. -->

## Second brain context

This project maintains a **persistent wiki vault** — a git-tracked set of
markdown pages that records everything learned, decided, and discovered across
all sessions. The vault is the single source of truth for:

- Architectural decisions and their rationale
- Domain concepts and how they apply here
- Known entities (services, teams, systems, APIs)
- Gotchas, failure modes, open questions

The wiki is maintained by `wikictl`, a CLI + MCP tool installed in this
environment.

## Tools available

```
python -m wikictl search "<query>" --limit 8
python -m wikictl affected <file>
python -m wikictl backlinks <page>
python -m wikictl log --tail 20
python -m wikictl log-append <kind> "<title>" --body "<rationale>"
python -m wikictl capture '<json>'
python -m wikictl lint
python -m wikictl status
```

## Mandatory workflow

### Before starting any task

Always search the wiki first:

```bash
python -m wikictl search "<task description>" --limit 5
```

Read the top results. Do not re-derive what's already documented.

### During the session

Log every significant decision as it happens:

```bash
python -m wikictl log-append decision "Use connection pooling for DB" \
  --body "Rationale: prevents exhaustion under load; max_pool=20"
```

### After completing the task

Produce a capture JSON and run it:

```json
{
  "session_summary": "< one sentence >",
  "tool": "antigravity",
  "log_kind": "capture",
  "pages": [
    {
      "type": "decision | concept | entity | analysis",
      "title": "Title",
      "slug": "slug",
      "content": "## Summary\n\n<markdown body>",
      "tags": ["tag1"],
      "merge": true
    }
  ]
}
```

```bash
python -m wikictl capture '<json above>'
```

Then run:
```bash
python -m wikictl lint
```

## Page creation guide

### Decision page (type: decision)
Fired when: a library choice, design pattern, API shape, or infrastructure
decision is made.

```markdown
## Context

<what situation led to this decision>

## Decision

<what was chosen, stated clearly>

## Rationale

<why this over alternatives>

## Consequences

<what changes downstream>

## Status

accepted | superseded-by: [[concepts/decisions/<new-slug>]]
```

### Concept page (type: concept)
Fired when: a domain term, pattern, or architectural idea is clarified.

```markdown
## Summary

<one-paragraph definition>

## How it works here

<project-specific usage>

## Related

- [[entities/<related-entity>]]
- [[concepts/decisions/<related-decision>]]
```

### Entity page (type: entity)
Fired when: a service, team, external system, or named actor is encountered.

```markdown
## What it is

<description>

## Responsibilities

- <responsibility 1>

## Key interfaces

- endpoint/API: <detail>

## Owned by

<team or person>
```

### Analysis page (type: analysis)
Fired when: an open question or investigation arises.

```markdown
## Question

<what is being investigated>

## Findings so far

<what is known>

## Open questions

- [ ] <unresolved item>

## Next steps

<what to do>
```

## Conventions

**Slugs:** `title.lower().replace(" ", "-").strip-special-chars`

**Wikilinks:** `[[concepts/auth-architecture|auth architecture]]`

**Citations:** `Claim here.[^src:source-slug]`

**Contradictions:** `<!-- CONTRADICTION: conflicts with decision X -->`

## Quality bar

A good wiki entry:
- Is specific to this project, not generic documentation
- Captures the *why*, not just the *what*
- Links to related pages with wikilinks
- Stays under 400 lines

A bad wiki entry:
- Restates what is obvious from the code
- Duplicates an existing page without merging
- Contains temporary debugging notes
- Is so generic it could apply to any project

## If Obsidian is open

If the user has Obsidian + the official Obsidian CLI enabled
(Obsidian Settings → General → "Command line interface"):

- **MCP mode:** pass `reveal: true` to `wiki_capture` so the
  freshly-written page is focused in the running Obsidian app. Use
  `wiki_open(page="...")` to surface any page on demand. Check
  `wiki_obsidian_status` first if you're unsure whether the CLI / app
  is available.
- **Instruction mode:** append `--reveal` when generating
  `wikictl capture` commands.

Both paths are silent no-ops when Obsidian isn't running — safe to
leave on permanently.

For Obsidian-native operations not modelled by wikictl, emit
`obsidian` CLI commands directly:

```
obsidian daily:append content="..."
obsidian property:set file="..." name="..." value="..."
obsidian unresolved
obsidian read file="..."
```

Rule of thumb: **`wiki_*` for structure, `obsidian` for UI surfacing.**
