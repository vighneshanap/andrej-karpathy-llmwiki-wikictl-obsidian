---
description: Open a page (or the vault root) in Obsidian. Uses the official Obsidian CLI when available, falls back to obsidian:// URI.
argument-hint: [page-slug-or-path]
---

Open in Obsidian: $ARGUMENTS

1. First call `wiki_obsidian_status` to check whether the Obsidian CLI
   is available and whether the app is running. Report what you find
   briefly.
2. Call `wiki_open(page="$ARGUMENTS")` — or `wiki_open()` with no page
   if `$ARGUMENTS` is empty (opens the vault root).
3. Report the launch result:
   - `method=cli` → page is now focused in the running Obsidian app
   - `method=uri` → an `obsidian://` URI was launched (auto-starts the
     app on most platforms)
4. If the CLI is unavailable AND the user might benefit from enabling
   it, mention the one-line setup hint: Obsidian → Settings → General
   → "Command line interface".

This command never errors — if Obsidian isn't installed at all,
`wiki_open` still produces a URI that the user can copy.
