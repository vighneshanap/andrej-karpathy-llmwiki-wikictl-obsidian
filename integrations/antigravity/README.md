# Antigravity — LLMWiki second brain integration

## Does Antigravity support MCP?

- **If yes (MCP-capable):** Follow the same setup as [Cursor](../cursor/README.md).
  Add wikictl as an MCP server and copy `wiki-brain.mdc` as your agent rules.
  You get fully automatic capture — Antigravity calls `wiki_capture` at end
  of every session.

- **If no (instruction-only):** Use `instructions.md` as your agent system
  prompt / custom instructions, and capture sessions manually via the
  VS Code tasks or `wiki-bridge.py`.

## Setup for MCP-capable Antigravity

### 1. Add wikictl MCP server

In Antigravity's MCP / tools settings:

```json
{
  "name": "wikictl",
  "command": "python",
  "args": ["-m", "wikictl", "serve-mcp", "--wiki-dir", "/path/to/wiki"]
}
```

### 2. Add agent instructions

Copy `instructions.md` into Antigravity's agent instructions field,
or adapt it as your project's system prompt.

### 3. Verify

Ask Antigravity: *"What wiki tools do you have?"*  
It should list `wiki_search`, `wiki_capture`, etc.

## Setup for instruction-only Antigravity

### 1. Add instructions to your agent

Paste `instructions.md` into your Antigravity agent's custom instructions.
Update the wiki path.

### 2. End-of-session capture

At the end of each session, ask Antigravity:
> "Generate the wiki capture JSON for this session."

It will produce a JSON block following the format in `instructions.md`.
Copy it and run:

```bash
python -m wikictl capture '<json>'
```

Or save to `.wiki/session-capture.json` and run:

```bash
python -m wikictl capture .wiki/session-capture.json
```

### 3. Alternatively: use wiki-bridge.py

If you export the Antigravity session as a text transcript, `wiki-bridge.py`
can convert it automatically:

```bash
python integrations/universal/wiki-bridge.py --from-file session.txt
```

See `integrations/universal/` for setup.

## Troubleshooting

| Symptom | Fix |
|---------|-----|
| Agent doesn't mention wiki | Ensure instructions.md is in the agent's system prompt |
| Wrong page types being created | Review the page type guide in instructions.md |
| Captured pages missing links | Remind agent to add wikilinks in the content field |
