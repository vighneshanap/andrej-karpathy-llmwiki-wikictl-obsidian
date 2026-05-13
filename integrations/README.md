# Integrations — LLMWiki second brain

These directories wire your LLMWiki vault into every AI coding tool you use.
Pick the one(s) that match your stack.

## Tool comparison

| Tool | MCP support | Auto-capture | Setup effort |
|------|-------------|-------------|--------------|
| **Claude Code** | ✅ native | ✅ fully automatic | already done (`CLAUDE.md` + MCP) |
| **Cursor** | ✅ native | ✅ fully automatic | 5 min |
| **Antigravity** | ✅ if MCP-capable | ✅ automatic | 5 min |
| **GitHub Copilot** | ❌ not yet | ⚡ one-keystroke | 10 min |
| **Any tool** | — | ⚡ via wiki-bridge.py | 5 min + API key |

## Directory layout

```
integrations/
  cursor/
    wiki-brain.mdc          ← Copy to .cursor/rules/ in your project
    README.md               ← Cursor setup guide
  vscode-copilot/
    copilot-instructions.md ← Copy to .github/copilot-instructions.md
    tasks.json              ← Copy to .vscode/tasks.json (or merge)
    README.md               ← Copilot + VS Code setup guide
  antigravity/
    instructions.md         ← Paste into Antigravity agent instructions
    README.md               ← Antigravity setup guide
  universal/
    wiki-bridge.py          ← Standalone Claude API bridge (any tool)
    README.md               ← Bridge usage guide
```

## The shared pattern

Every integration follows the same two-path model:

```
WRITE PATH                              READ PATH
──────────────────────────────          ────────────────────────────────
You work in Tool X                      You start a session
  ↓                                       ↓
Agent observes: decisions, concepts     Agent calls wiki_search / CLI
  ↓                                       ↓
Calls wiki_capture or `capture` CLI     Gets 3-8 targeted pages
  ↓                                       ↓
Wiki pages written + log updated        Tool answers with your domain knowledge
```

## Start here

1. **Cursor** → [cursor/README.md](cursor/README.md) — best experience, fully automatic
2. **Copilot** → [vscode-copilot/README.md](vscode-copilot/README.md) — one-keystroke capture
3. **Antigravity** → [antigravity/README.md](antigravity/README.md) — MCP or instruction mode
4. **Any tool** → [universal/README.md](universal/README.md) — paste transcript, get wiki pages

## Using multiple tools together

The vault is shared across all tools. A decision captured in Cursor is
instantly visible to Copilot and Claude Code because they all read from the
same `wiki/` directory and query the same SQLite cache.

No sync required. No duplication. One vault, many tools.
