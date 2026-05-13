# GitHub Copilot in VS Code — LLMWiki second brain integration

Copilot doesn't have native MCP support (as of mid-2026), so the integration
works through two channels:

1. **Instruction layer** — `.github/copilot-instructions.md` tells Copilot how
   to think about the wiki and what to produce at end of session.
2. **Command layer** — VS Code tasks let you run `wikictl` commands with a
   keybinding so capturing a session takes one keystroke.

The result: Copilot knows the wiki exists and tells you what to capture.
You run one command to persist it.

## Setup (10 minutes)

### 1. Copy the instruction file

```
cp integrations/vscode-copilot/copilot-instructions.md \
   your-project/.github/copilot-instructions.md
```

Open the file and fill in the `PROJECT SPECIFICS` section (stack, domain, etc.)
and update the wiki path.

Copilot reads this file automatically in every chat session for that workspace.

### 2. Add VS Code tasks

```
cp integrations/vscode-copilot/tasks.json your-project/.vscode/tasks.json
```

If you already have tasks, merge the `tasks` and `inputs` arrays.

### 3. Bind keyboard shortcuts (recommended)

Open `keybindings.json` (**Ctrl+Shift+P → Open Keyboard Shortcuts (JSON)**):

```json
[
  {
    "key": "ctrl+shift+w",
    "command": "workbench.action.tasks.runTask",
    "args": "Wiki: Search"
  },
  {
    "key": "ctrl+shift+alt+w",
    "command": "workbench.action.tasks.runTask",
    "args": "Wiki: Capture session (from clipboard)"
  },
  {
    "key": "ctrl+shift+l",
    "command": "workbench.action.tasks.runTask",
    "args": "Wiki: Lint"
  }
]
```

## The daily workflow

### Start of session

1. Open Copilot chat
2. Type: `Check the wiki for anything relevant to: <your task>`

   Copilot will run `python -m wikictl search "<topic>"` via a code block.
   Run it in the VS Code terminal, or press **Ctrl+Shift+W** to trigger the
   task directly.

3. Copilot sees what's already known → no re-deriving old decisions.

### During session

When you or Copilot makes a decision, log it immediately:

**Ctrl+Shift+P → Run Task → Wiki: Log decision**

Or ask Copilot at any point:
> "Log this decision to the wiki: we're using RS256 over HS256 because of
> key rotation requirements."

Copilot will give you the exact `wikictl log-append` command to run.

### End of session

1. Ask Copilot in chat:
   > "Summarise this session and generate the wiki capture JSON so I can
   > save it to my second brain."

2. Copilot produces a JSON block matching the capture spec in
   `copilot-instructions.md`.

3. Copy the JSON.

4. **Ctrl+Shift+Alt+W** → paste JSON → press **Ctrl+D** (Linux/Mac) or
   **Ctrl+Z** (Windows).

5. Pages appear in your wiki. Done.

### Alternative: AI-powered auto-bridge

If you save the chat transcript to a file, `wiki-bridge.py` can convert it
automatically using the Claude API:

1. Export/copy the Copilot chat session to `.wiki/session-transcript.txt`
2. Set `ANTHROPIC_API_KEY` in your environment
3. **Ctrl+Shift+P → Run Task → Wiki: Bridge (AI-powered capture from transcript)**

See `integrations/universal/` for setup.

## What gets captured

Copilot is instructed to identify:

| What | Page type | Example |
|------|-----------|---------|
| Library/framework choices | `decision` | "Use Zod for runtime validation" |
| Architecture patterns used | `concept` | "Repository pattern for data access" |
| Services and systems touched | `entity` | "Stripe webhook handler" |
| Unexpected findings | `analysis` | "Rate limiter doesn't handle burst correctly" |
| Open questions | `analysis` + tag `open-question` | "Should we cache at CDN or origin?" |

## Troubleshooting

| Symptom | Fix |
|---------|-----|
| Copilot doesn't mention the wiki | Check `.github/copilot-instructions.md` exists and has content |
| `python -m wikictl` not found | Run from the virtualenv where wikictl is installed, or use full path |
| Task hangs on stdin | Press Ctrl+D (Linux/Mac) or Ctrl+Z + Enter (Windows) to close stdin |
| JSON parse error | Check for unescaped quotes in the content field |
