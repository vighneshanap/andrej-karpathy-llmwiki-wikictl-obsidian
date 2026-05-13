# Universal wiki-bridge

`wiki-bridge.py` converts **any** AI session transcript into wiki pages
automatically using the Claude API. It works with every tool regardless of
whether that tool supports MCP.

```
Session transcript (text)
         ↓
   wiki-bridge.py
         ↓  (Claude API call)
   Extracts: decisions, concepts, entities, open questions
         ↓  (wikictl capture)
   Wiki pages written / updated
```

## Requirements

```bash
pip install anthropic           # Claude API client
export ANTHROPIC_API_KEY=sk-ant-...
```

`wikictl` must also be installed and a wiki must exist (run `wikictl init`
if you haven't already).

## Quick start

```bash
# Save a Copilot/Cursor/Antigravity chat to a text file, then:
python integrations/universal/wiki-bridge.py --from-file session.txt --tool copilot

# From stdin (pipe from clipboard):
pbpaste | python wiki-bridge.py --tool cursor          # macOS
xclip -o | python wiki-bridge.py --tool cursor         # Linux
Get-Clipboard | python wiki-bridge.py --tool copilot   # Windows PowerShell

# From a git diff:
git diff HEAD~1 | python wiki-bridge.py --context "refactored auth middleware"

# Dry-run first to see what would be written:
python wiki-bridge.py --from-file session.txt --dry-run --pretty
```

## All options

```
--from-file FILE     Read transcript from file (default: stdin)
--tool TOOL          copilot | cursor | antigravity | claude-code | unknown
--context TEXT       One-line description of the session
--wiki-dir DIR       Wiki root (default: $WIKI_DIR or auto-detect)
--model MODEL        Claude model (default: claude-3-5-haiku-20241022)
--dry-run            Print JSON without writing to wiki
--pretty             Pretty-print JSON output
--output-json FILE   Save extracted JSON for review/editing
```

## How it works

1. Reads the transcript (file, stdin, or piped input)
2. Sends it to Claude with a structured extraction prompt
3. Claude returns a JSON capture spec identifying:
   - **Decisions** — library choices, architecture choices, config decisions
   - **Concepts** — domain terms, patterns, architectural ideas clarified
   - **Entities** — named services, teams, systems, APIs encountered
   - **Analysis** — investigations, open questions, unexpected findings
4. `wiki-bridge.py` passes the spec to `wikictl capture`
5. Pages are written/updated; log entry appended

## Cost

- Uses `claude-3-5-haiku-20241022` by default (fast and cheap)
- A typical 10-minute session transcript (~2k tokens) costs < $0.01
- Switch to Sonnet for better extraction quality on complex sessions:
  `--model claude-sonnet-4-5`

## VS Code integration

The `vscode-copilot/tasks.json` includes a "Wiki: Bridge" task that wires
this up as a keybinding. See `integrations/vscode-copilot/README.md`.

## Editing before writing

Use `--dry-run --output-json review.json` to get the extracted spec, edit it,
then write it manually:

```bash
python wiki-bridge.py --from-file session.txt \
  --dry-run --output-json .wiki/review.json

# Edit .wiki/review.json to your satisfaction, then:
python -m wikictl capture .wiki/review.json
```

## Environment variables

| Variable | Default | Purpose |
|----------|---------|---------|
| `ANTHROPIC_API_KEY` | required | Claude API authentication |
| `WIKI_DIR` | auto-detect | Wiki root path |
| `WIKI_BRIDGE_MODEL` | `claude-3-5-haiku-20241022` | Default model |
