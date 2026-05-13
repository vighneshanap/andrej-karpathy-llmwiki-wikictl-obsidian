# Slash commands for Claude Code

The `claude-code` integration ships **eight slash commands** that wrap
common wiki workflows. They're discoverable in Claude Code's
auto-complete, self-documenting, and faster than the natural-language
equivalents — but the natural-language path keeps working, so use
whichever fits the moment.

## Install

```bash
wikictl install-integration claude-code
```

Files land at `.claude/commands/*.md` in your project. Claude Code
picks them up automatically — no restart needed.

For **global** availability across every Claude Code session, install
to your home dir instead:

```bash
wikictl install-integration claude-code --target ~
```

(Files go to `~/.claude/commands/`.)

## Reference

### `/wiki-status`

```
/wiki-status
```

Quick vault pulse-check. Reports:
- Total pages by type
- Source ingestion ratio (X of Y ingested, lists pending raw files)
- Health flags: orphans, contradictions, stale pages
- Last ingest timestamp

Highlights anything concerning. Doesn't enumerate every issue — that's
what `/wiki-lint` is for.

### `/wiki-ingest <raw-file>`

```
/wiki-ingest raw/earnings-call-2026-04.md
/wiki-ingest raw/architecture-rfc-001.md
```

Full ingestion workflow on a file in `raw/`. The agent:

1. Reads the source in full
2. Runs `wiki_affected` to see what's likely impacted
3. **Discusses with you first** — surfaces takeaways, asks what to emphasise
4. Writes `wiki/sources/<slug>.md`
5. Updates affected entity/concept pages with `[^src:slug]` citations
6. Flags conflicts as `<!-- CONTRADICTION -->` instead of overwriting
7. Creates new entity/concept pages for new things
8. Refreshes `wiki/index.md`
9. Calls `wiki_log_append kind=ingest`
10. Reports back what changed

### `/wiki-affected <raw-file>`

```
/wiki-affected raw/new-spec.md
```

**Recon only.** Shows which existing pages a new source would impact
without writing anything. Good before `/wiki-ingest` if you want to
see scope first.

### `/wiki-ask <question>`

```
/wiki-ask what's our pricing tier with Acme?
/wiki-ask why did we choose RS256 over HS256?
/wiki-ask what changed in the auth flow last quarter?
```

The agent searches the wiki, reads the top hits, and answers with
`[[wikilink]]` references and `[^src:slug]` citations.

If the question requires synthesis across multiple pages, the agent
**offers** to file the answer under `wiki/analyses/` so you don't
re-derive it later. Files only with your confirmation.

### `/wiki-capture [optional summary]`

```
/wiki-capture
/wiki-capture refactored auth to add MFA
```

End-of-session persistence. The agent:

1. Reflects on what happened in the session
2. Identifies durable knowledge — decisions, concepts, entities, open
   questions
3. Skips trivia (tab completions, syntax questions, debugging output)
4. Builds a `CaptureSpec` and calls `wiki_capture(reveal=true)`
5. Runs `wiki_lint` to check for new orphans
6. Reports what was created/updated

If there's nothing worth capturing, the agent says so instead of
forcing a write. **Quality over quantity.**

### `/wiki-lint`

```
/wiki-lint
```

Walks through health issues in priority order:
1. `broken-link`
2. `contradiction`
3. `un-ingested`
4. `orphan`
5. `stale`
6. `uncited`

For each category: count, examples, proposed fixes. Doesn't auto-apply.

### `/wiki-open [page]`

```
/wiki-open
/wiki-open auth-architecture
/wiki-open concepts/decisions/use-rs256-for-jwt
```

Opens the vault (or a specific page) in Obsidian. Uses the official
Obsidian CLI when available, falls back to the `obsidian://` URI
scheme. Never errors — if Obsidian isn't installed, you still get a
clickable URI.

### `/wiki-graph <page> [depth]`

```
/wiki-graph auth-architecture
/wiki-graph payment-service 2
```

Shows the local link neighborhood: outbound links (what it
references), inbound links (what references it), and patterns like
orphans, hubs, and dead-ends. Read-only.

## Common workflows

**Onboard a new source:**
```
/wiki-affected raw/spec.md     # see what would change
/wiki-ingest raw/spec.md       # do the ingest
/wiki-lint                     # health-check
```

**Investigate something:**
```
/wiki-ask why did we choose Postgres over Mongo
/wiki-graph postgres-decision  # see related decisions
/wiki-open postgres-decision   # open in Obsidian for context
```

**End-of-session capture:**
```
/wiki-capture
/wiki-status                   # what does the vault look like now
```

**Quick health check:**
```
/wiki-status
/wiki-lint                     # only if status flags issues
```

## Slash commands vs natural language

Both produce the same workflow. The agent reads `CLAUDE.md` and follows
the same procedural rules either way. Pick the path that fits:

| Situation | Better |
|-----------|--------|
| You know exactly what you want | Slash command (`/wiki-ingest raw/foo.md`) |
| You're exploring or chatting | Natural language (`"what changed in auth recently"`) |
| You want autocomplete + arg hints | Slash command |
| Composing a complex multi-step ask | Natural language |
| The same task you do daily | Slash command (faster) |

Most users settle on slash commands for the routine operations
(`/wiki-status`, `/wiki-capture`, `/wiki-lint`) and natural language
for everything else.

## Customising the commands

Each command is a markdown file with frontmatter. Edit freely — Claude
Code re-reads them on each invocation, no rebuild needed.

Common customisations:

- **Add project defaults** — e.g. always pass `type="decision"` to
  `/wiki-ask` for an ADR-heavy project
- **Change the priority order** in `/wiki-lint` if your project's
  pain points are different
- **Tighten or relax capture criteria** in `/wiki-capture`

If you make a generally-useful change, consider sending it as a PR —
contributions to `integrations/claude-code/commands/` are welcome.

## Prerequisites

- Claude Code installed
- The wikictl MCP server registered in Claude Code
  (see [setup-claude-code.md](setup-claude-code.md))
- A wiki vault initialised with `wikictl init`
- Optional: `wikictl init --obsidian` for clean Obsidian defaults +
  `/wiki-open` working out of the box

## Updating the commands

When wikictl ships new versions of the slash commands, re-run with
`--overwrite`:

```bash
wikictl install-integration claude-code --overwrite
```

Your customisations to `.claude/commands/*.md` will be replaced — make
sure they're in version control if you've edited them.
