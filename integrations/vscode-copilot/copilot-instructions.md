# GitHub Copilot instructions — LLMWiki second brain

<!-- Copy this file to .github/copilot-instructions.md in your project.
     Edit the PROJECT SPECIFICS section for your stack. -->

## About this project

<!-- EDIT THIS SECTION -->
- **Stack:** <your stack, e.g. Python + FastAPI + PostgreSQL>
- **Team size:** <n people>
- **Domain:** <brief description>
<!-- END EDIT -->

## LLMWiki second brain

This project maintains a **persistent wiki vault** at `<path-to-your-wiki>`.
The wiki is the authoritative source for decisions, architecture, domain
concepts, and known gotchas. It compresses everything learned across all
sessions into always-available markdown pages.

**Before answering any question**, check what the wiki already knows:
```
Run: python -m wikictl search "<topic>" --limit 5
```

**At the end of every session**, capture what was learned:
```
Run: python -m wikictl capture <spec.json>
```

## Session workflow

### Start of session
1. Run `python -m wikictl search "<task keyword>" --limit 5`
2. Read the top hits — they contain prior decisions and context
3. Do not contradict the wiki silently — if you disagree, note it

### During session
- When a non-obvious decision is made, log it immediately:
  ```
  python -m wikictl log-append decision "Use X over Y" --body "Rationale: ..."
  ```

### End of session
1. Summarise this session in one sentence
2. List: decisions made, concepts clarified, entities encountered
3. Generate the capture JSON (see format below)
4. Run: `python -m wikictl capture '<json>'`
5. Run: `python -m wikictl lint` — fix any orphans or broken links

## Capture JSON format

At end of session, produce JSON in this exact shape:

```json
{
  "session_summary": "one sentence describing what was accomplished",
  "tool": "copilot",
  "log_kind": "capture",
  "pages": [
    {
      "type": "decision",
      "title": "Human-readable title of the decision",
      "slug": "slug-of-decision",
      "content": "## Rationale\n\n<why this choice>\n\n## Consequences\n\n<what changes>",
      "tags": ["relevant-tag"],
      "merge": false
    },
    {
      "type": "concept",
      "title": "Name of concept",
      "slug": "concept-slug",
      "content": "## Summary\n\n<what it is>\n\n## Usage here\n\n<how we use it>",
      "merge": true
    }
  ]
}
```

Then run:
```bash
python -m wikictl capture '<json>'
```

Or save to a temp file:
```bash
python -m wikictl capture /tmp/session-capture.json
```

## Page type guide

| type | use for | saved to |
|------|---------|----------|
| `entity` | People, services, systems, teams, APIs | `wiki/entities/` |
| `concept` | Domain ideas, patterns, architectural thinking | `wiki/concepts/` |
| `decision` | Architectural decision records (ADRs) | `wiki/concepts/decisions/` |
| `source` | External documents ingested as raw sources | `wiki/sources/` |
| `analysis` | Investigations, comparisons, open questions | `wiki/analyses/` |

## Writing conventions

**Wikilinks** — link related pages:
```markdown
See [[concepts/auth-architecture|auth architecture]] for context.
```

**Citations** — cite raw sources:
```markdown
This reduces latency by 40%.[^src:benchmark-report-2025]
```

**Contradictions** — mark conflicts:
```markdown
<!-- CONTRADICTION: this conflicts with the decision in use-rs256-for-jwt.md -->
```

## What belongs in the wiki

✅ Decisions and their rationale  
✅ Domain concepts and how they work here specifically  
✅ Gotchas, limitations, known failure modes  
✅ Entity relationships (what calls what, who owns what)  
✅ Open questions (type: analysis, tag: open-question)  

❌ Implementation details that belong in code comments  
❌ Temporary notes or debugging output  
❌ Things that will change within 24 hours  
❌ Secrets, credentials, PII  

## If Obsidian is open

If the user has Obsidian installed and the official Obsidian CLI
enabled (Obsidian Settings → General → "Command line interface"),
append `--reveal` to your suggested capture command:

```bash
python -m wikictl capture --reveal '<json>'
```

This focuses the freshly-written page in the running Obsidian app.
Silent no-op if Obsidian isn't running — safe to suggest unconditionally.

For Obsidian-native things wikictl doesn't model — daily notes,
in-place property edits, unresolved-link audits — emit the
corresponding `obsidian` CLI commands instead, and let the user run
them:

```bash
obsidian daily:append content="..."
obsidian property:set file="..." name="..." value="..."
obsidian unresolved
obsidian read file="..."     # surfaces the rendered page in Obsidian's pane
```

Rule of thumb: **for wiki structure (search, capture, lint) use
`wikictl`; for surfacing things in the user's running Obsidian UI use
`obsidian`.**
