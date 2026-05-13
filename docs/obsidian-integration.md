# Obsidian integration

`wikictl` plays well with [Obsidian](https://obsidian.md). The vault is
plain markdown, wikilinks use the same `[[…]]` syntax, and frontmatter
is YAML on both sides — so Obsidian can open a wiki vault as-is, with
**zero configuration**. This page explains:

1. What "integration" buys you on top of that default compatibility
2. The three new wikictl commands that hook into Obsidian
3. The official **Obsidian CLI** and how wikictl uses it
4. Recommended Obsidian settings for a wiki vault
5. The dual-tool model — when AI agents should reach for `obsidian`
   commands instead of `wiki_*` tools

---

## "It already works" — the zero-setup baseline

You can stop reading after this section if you just want to view your
wiki in Obsidian.

```
1. Run wikictl init <path>            # creates the vault
2. Open Obsidian                      # File → Open vault → <path>
3. Done.
```

You'll get:

- The wiki tree in Obsidian's file explorer
- Wikilinks rendered with click-through
- Frontmatter properties shown in the side panel
- The graph view, backlinks pane, and search — all working out of the box

What you'll **also** see, by default:

- The hidden `.wiki/` folder with the SQLite cache (Obsidian usually
  ignores dotfiles, but advanced users may have shown them)
- The `raw/` folder, including `raw/assets/` for binary attachments

The optional `wikictl init --obsidian` flag (below) hides the noise and
sets sensible defaults for you.

---

## What wikictl adds on top — three commands

### 1. `wikictl init --obsidian`

When you scaffold a new vault with this flag, wikictl writes a minimal
`.obsidian/` config so the first launch in Obsidian is clean:

```bash
wikictl init ~/brain --obsidian
```

This creates:

```
~/brain/
├── .obsidian/
│   ├── app.json              ← attachmentFolderPath = "raw/assets"
│   │                            userIgnoreFilters   = [".wiki/", "raw/assets/"]
│   │                            newFileFolderPath   = "wiki"
│   ├── appearance.json       ← (default theme)
│   ├── community-plugins.json
│   └── core-plugins.json     ← sensible defaults: graph, backlinks, search,
│                                templates, daily-notes, command-palette, etc.
└── .gitignore                ← gains .obsidian/workspace.json (per-machine UI)
```

After this, Obsidian opens the vault without the `.wiki/` folder
cluttering the file explorer, and attachments dragged in go to
`raw/assets/`.

> If you already have a vault and want the same config, just rerun
> `wikictl init --obsidian <path>` — it won't overwrite existing files.

### 2. `wikictl open [page]`

Opens the vault (or a specific page) in Obsidian.

```bash
wikictl open                       # opens the vault root
wikictl open concepts/auth         # opens that page
wikictl open use-rs256-for-jwt     # opens by slug
wikictl open auth --vault brain    # override the vault name
wikictl open --print               # print the URI/command, don't launch
wikictl open --uri-only            # force the obsidian:// URI even if CLI is present
```

The command uses a **two-tier launch strategy**:

1. **If the official Obsidian CLI is on PATH** → runs
   `obsidian read path=<resolved-path>`. The CLI focuses the page in
   the running app and auto-launches Obsidian on most platforms if it
   isn't already running.
2. **Otherwise** → builds an `obsidian://open?vault=…&file=…` URI and
   launches it via the OS handler. Works on Windows, macOS, and Linux
   without any extra dependency.

`--uri-only` forces tier 2 even when tier 1 is available — useful when
you want consistent behaviour or are debugging.

### 3. `wikictl obsidian-status`

Diagnostic command. Reports what wikictl thinks of your Obsidian setup:

```
$ wikictl obsidian-status

Obsidian status
+----------------------+----------------------------------------------+
| Obsidian CLI on PATH | yes                                          |
| CLI path             | /usr/local/bin/obsidian                      |
| App running          | yes                                          |
| Vault name           | brain                                        |
| Sample URI           | obsidian://open?vault=brain                  |
+----------------------+----------------------------------------------+

Obsidian CLI ready and app is running — full integration available,
including `wikictl capture --reveal`.
```

If something's wrong (CLI not installed, app not running, vault name
isn't what you expected) the notes section explains it.

---

## The official Obsidian CLI

Obsidian ships a first-party CLI in current desktop builds. Enable it:

1. **Update Obsidian** to the latest version
2. **Settings → General → "Command line interface"** → enable
3. Follow the on-screen install instructions (adds the `obsidian`
   binary to your PATH):
   - **macOS:** symlinks `/usr/local/bin/obsidian`
   - **Windows:** drops an `Obsidian.com` redirector next to `Obsidian.exe`
   - **Linux:** copies the binary to `~/.local/bin/obsidian` (must be on PATH)

Verify:

```bash
obsidian help    # lists all commands
```

> **Prerequisite:** the Obsidian app must be **running** for most
> commands to work. The CLI is an IPC wrapper around the running app,
> not a standalone process. wikictl always falls back gracefully when
> the app is closed.

### What the CLI gives you that the URI scheme doesn't

| Capability | URI scheme | Obsidian CLI |
|------------|-----------|--------------|
| Open a vault | yes | yes |
| Open a specific file | yes | yes |
| Read a file's contents | no | `obsidian read file=…` |
| Create / append to a note | no | `obsidian create / append` |
| Search | no | `obsidian search query=…` |
| Daily-note operations | no | `obsidian daily:read` / `daily:append` |
| Set a frontmatter property in place | no | `obsidian property:set` |
| Backlinks for a file | no | `obsidian backlinks file=…` |
| Unresolved links across the vault | no | `obsidian unresolved` |
| Tasks across the vault | no | `obsidian tasks` |
| List vault tags | no | `obsidian tags` |
| Plugin reload, devtools | no | `obsidian plugin:reload` etc. |

wikictl doesn't wrap these — the agent (or you) calls them directly via
shell when needed. wikictl uses the CLI only for the two narrow cases
where it matters: launching pages (`wikictl open`) and revealing freshly
captured pages (`wikictl capture --reveal`).

---

## `wikictl capture --reveal`

When you (or an agent) capture a session, you can have the
freshly-written page focused in Obsidian automatically:

```bash
wikictl capture --reveal '<json-spec>'
```

If the Obsidian CLI is installed **and** the app is running, the first
created/updated page is brought to focus right after the write. If
either prerequisite is missing, `--reveal` is a silent no-op — safe to
leave on permanently.

The MCP tool exposes the same option:

```python
wiki_capture(
  spec_json="...",
  reveal=True,        # ← new in this release
)
```

So an agent in Cursor / Claude Code / Antigravity can opt into reveal
on its own when the user has Obsidian set up.

---

## Round-trip safety

### Wikilink fragments are preserved

Earlier versions of wikictl silently stripped `#section` and
`^block-id` from wikilinks during reindex. That broke round-trips:
authoring `[[concepts/auth#mfa]]` in Obsidian and then having wikictl
re-index would lose the fragment.

**Fixed.** Both forms are now preserved on the `WikiLink` dataclass via
a new `fragment` field, and the raw target survives serialisation. The
SQLite link graph still indexes by page path (the fragment doesn't
affect resolution), but the on-disk markdown round-trips losslessly.

### Frontmatter

wikictl writes these frontmatter keys:

```yaml
type: ...
title: ...
slug: ...
created: 2026-05-08
updated: 2026-05-08
source-tool: cursor
tags: [...]
sources: [...]
```

Obsidian recognises `tags` natively. The other fields are unknown to
Obsidian, which simply ignores them — no conflict. wikictl in turn
ignores Obsidian-specific fields like `aliases` and `cssclasses` if you
add them in Obsidian; they round-trip on disk.

### `.wiki/cache.db`

Lives inside the vault but is hidden by:

1. The `.` prefix on the parent folder (Obsidian ignores by default)
2. The `userIgnoreFilters` entry written by `init --obsidian`
3. The `.gitignore` entry (so it doesn't pollute git status)

If you ever need to rebuild it: `wikictl reindex`. It takes seconds for
even large vaults.

---

## Recommended Obsidian settings

If you skipped `init --obsidian`, these are the settings worth checking
for a wiki-style vault:

**Settings → Files & Links**
- Default location for new notes: `wiki/`
- Default location for new attachments: `raw/assets/`
- Detect all file extensions: off (you don't want `.json` cache files
  showing up as notes)

**Settings → Files & Links → Excluded files**
- Add `.wiki/` to hide the cache
- Add `raw/assets/` to keep attachments out of search

**Settings → Files & Links → Always update internal links: on**
- Renaming a wiki page should rewrite incoming links automatically.
  wikictl's `wikictl reindex` will pick the new paths up next time.

**Settings → Core plugins**
- Daily notes: useful but lives separately from `wiki/log.md`. They
  serve different purposes — see "Dual-tool model" below.
- Templates: point at `.wiki/templates/` for entity / concept / decision
  / source / analysis page skeletons (wikictl writes these on init).
- Graph view: filter by `type:` frontmatter to colour entities,
  concepts, decisions differently.

**Settings → Hotkeys**
- Pin "Quick switcher" — fastest way to jump to a page by slug.

### Companion plugins worth installing

These are community plugins that complement (not replace) wikictl's
features. None are required.

- **[Dataview](https://blacksmithgu.github.io/obsidian-dataview/)** —
  query frontmatter as a database. Useful for views like "all decisions
  made this month" or "all open-question analyses".
- **[Templater](https://silentvoid13.github.io/Templater/)** — richer
  template scripting than Obsidian's built-in templates. Pairs well
  with the page templates in `.wiki/templates/`.
- **[Linter](https://platers.github.io/obsidian-linter/)** — auto-fix
  frontmatter formatting on save. Configure to leave wikictl-managed
  fields alone (`type`, `slug`, `created`, etc.).

Avoid plugins that rewrite wikilink syntax — wikictl expects the
standard `[[target|alias]]` form.

---

## The dual-tool model — wikictl vs Obsidian CLI

When you have **both** wikictl and the Obsidian CLI installed and the
app is running, an AI agent has two complementary toolsets:

| Need | Use | Why |
|------|-----|-----|
| Search vault content | `wiki_search` (MCP) | Fast, deterministic, works without Obsidian running |
| Find pages affected by a new source | `wiki_affected` (MCP) | Unique to wikictl — BM25 + entity matching |
| Capture session output | `wiki_capture` (MCP) | Wiki schema, log entry, lint integration |
| Lint health | `wiki_lint` (MCP) | Wiki-specific checks (uncited claims, broken links, stale pages) |
| Open a page in Obsidian | `wiki_open` (MCP) or `wikictl open` | Surfaces in user's UI, two-tier launch |
| Append a one-liner to today's daily note | `obsidian daily:append content=…` (shell) | Daily-note semantics live in Obsidian, not wikictl |
| List Obsidian's view of unresolved links | `obsidian unresolved` (shell) | Cross-check against `wiki_lint`'s broken-link list |
| Read a file's content via Obsidian (markdown rendered) | `obsidian read file=…` (shell) | If you want the rendered view in the UI |
| Set a frontmatter property in place | `wiki_capture` with `merge: true` for new content; `obsidian property:set` (shell) for surgical edits | Different write semantics |
| Live tasks across vault | `obsidian tasks` (shell) | wikictl doesn't track tasks |

Rule of thumb:

- **Read / write / lint the wiki structure** → wikictl tools (offline,
  fast, integrates with the link graph)
- **Surface things in the user's running Obsidian UI** → Obsidian CLI

wikictl never *requires* the Obsidian CLI. The features above are
opt-in upgrades when both are present.

---

## See also

- [vault-patterns.md](vault-patterns.md) — per-project / centralised /
  hybrid vault layouts. Each works fine with Obsidian.
- [setup-claude-code.md](setup-claude-code.md), [setup-cursor.md](setup-cursor.md),
  [setup-copilot.md](setup-copilot.md), [setup-antigravity.md](setup-antigravity.md)
  — each per-tool guide ends with a short "If Obsidian is open"
  section explaining when the agent reaches for `obsidian` shell
  commands.
- [mcp-integration.md](mcp-integration.md) — full schema for
  `wiki_open`, `wiki_obsidian_status`, and the `reveal` parameter on
  `wiki_capture`.
- [cli-reference.md](cli-reference.md) — flag-by-flag reference for
  `open`, `obsidian-status`, `init --obsidian`, `capture --reveal`.

---

## Troubleshooting

| Symptom | Likely cause | Fix |
|---------|--------------|-----|
| `wikictl open` says "Obsidian CLI not on PATH" | CLI not enabled in Obsidian | Settings → General → Command line interface, follow install steps |
| `wikictl open` launches the wrong vault | Vault name mismatch | Pass `--vault NAME` or set `[obsidian] vault_name = "..."` in `.wiki/config.toml` |
| `wikictl capture --reveal` does nothing | Obsidian app isn't running | Start Obsidian, retry; or just open the vault manually after capture |
| `[[page#section]]` link breaks after reindex | Pre-fix wikictl version | Upgrade — fragment preservation is in this release. Run `wikictl reindex` after upgrading |
| `.wiki/` shows up in Obsidian's file explorer | First launch with no `--obsidian` config | Re-run `wikictl init --obsidian <vault>`, or add `.wiki/` to Settings → Files & Links → Excluded files manually |
| Obsidian indexes the cache and stalls | Same | Same fix |
| The Obsidian CLI is installed but `wikictl obsidian-status` says "App running: no" | The eval probe timed out | App might be busy / paused; retry. The probe is best-effort |
