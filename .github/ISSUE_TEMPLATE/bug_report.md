---
name: Bug report
about: Something in wikictl behaves wrong
title: "[bug] "
labels: bug
assignees: ''
---

## What happened

A clear description of what went wrong.

## What you expected

What did you expect to happen instead?

## Reproduction

Minimal steps so a maintainer can reproduce it locally:

```bash
# 1. Setup
wikictl init /tmp/repro

# 2. The command that broke
wikictl <something> ...
```

## Output

Paste the **full** output (not just the error line). Wrap in a code block:

```
<paste here>
```

## Environment

- `wikictl --version`:
- Python version: (`python --version`)
- OS: (Windows 11 / macOS 14 / Ubuntu 24.04 / …)
- Install method: (`pip install -e .` / `uv pip install` / packaged wheel / …)
- Vault layout: (per-project / centralised / hybrid)
- Relevant env vars: (`WIKI_DIR`, `ANTHROPIC_API_KEY`, …)

## `wikictl status` output

```
<paste output of `wikictl status` if the bug touches your vault>
```

## Additional context

Anything else worth knowing — does the bug happen on every vault or just one,
recently changed something, etc.
