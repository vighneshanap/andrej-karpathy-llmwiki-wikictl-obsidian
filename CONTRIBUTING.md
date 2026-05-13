# Contributing to wikictl

Thanks for your interest in `wikictl`! This document explains how to set
up a development environment, run tests, and submit a contribution that
will land cleanly.

`wikictl` is **the tooling half** of the LLM-wiki pattern (the agent
half is whatever LLM is driving — Claude Code, Cursor, Copilot,
Antigravity, …). The pattern itself is from
[Andrej Karpathy's gist on the LLM Wiki](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f);
this codebase is just a sharp, deterministic CLI + MCP server for the
bookkeeping primitives that pattern needs.

## Project structure

```
wikictl/
├── src/wikictl/         ← package source
│   ├── cli.py           ← Typer CLI surface (one command per @app.command)
│   ├── mcp_server.py    ← FastMCP server (one tool per @mcp.tool)
│   ├── wiki.py          ← public Wiki class (orchestrates everything)
│   ├── parser.py        ← markdown / frontmatter / wikilink / citation parser
│   ├── graph.py         ← SQLite link-graph + raw-source registry
│   ├── search.py        ← BM25 search
│   ├── lint.py          ← health checks
│   ├── log.py           ← structured log.md parser
│   ├── capture.py       ← session-to-wiki write path
│   ├── obsidian.py      ← Obsidian CLI / URI integration
│   ├── install.py       ← `install-integration` command
│   ├── config.py        ← config.toml dataclasses
│   ├── watch.py         ← filesystem watcher
│   └── templates/       ← bundled CLAUDE.md + page skeletons
├── integrations/        ← per-AI-tool config files (also packaged as data)
│   ├── cursor/          ← .cursor/rules/wiki-brain.mdc
│   ├── vscode-copilot/  ← .github/copilot-instructions.md + .vscode/tasks.json
│   ├── antigravity/     ← agent instructions
│   └── universal/       ← wiki-bridge.py for non-MCP tools
├── tests/               ← pytest suite (one file per module)
└── docs/                ← user-facing documentation
```

## Setting up a dev environment

### With `uv` (recommended)

```bash
git clone https://github.com/vighneshanap/wikictl
cd wikictl
uv sync --all-extras
uv run pytest
uv run mypy src/wikictl
```

`uv sync` installs the package in editable mode plus all optional dev
dependencies, generating `uv.lock` if it doesn't exist. Re-run after
pulling.

If you change `pyproject.toml` dependencies, regenerate the lockfile
and commit it:

```bash
uv lock
```

Behind a corporate TLS proxy that intercepts certificates? `uv` may
fail with "invalid peer certificate" while `pip` works fine. Two
options: (1) configure your corporate cert bundle for uv via
`SSL_CERT_FILE` / `REQUESTS_CA_BUNDLE`, or (2) skip uv locally and use
the pip flow below — CI generates `uv.lock` on every run regardless.

### With pip + venv

```bash
git clone https://github.com/vighneshanap/wikictl
cd wikictl
python -m venv .venv
. .venv/bin/activate         # Windows: .venv\Scripts\activate
pip install -e '.[dev]'
pytest
mypy src/wikictl
```

### Pre-commit hooks (optional but recommended)

```bash
uv tool install pre-commit   # or: pipx install pre-commit
pre-commit install
```

This will run `ruff` (lint + format) and `mypy` before each commit. The
same checks run in CI regardless — pre-commit just catches them earlier.

## Running tests

```bash
pytest                              # all tests
pytest tests/test_capture.py        # one file
pytest -k obsidian                  # by name pattern
pytest -v                           # verbose
```

The whole suite should pass on Linux, macOS, and Windows. CI runs the
matrix automatically on every PR.

## Type checking

```bash
mypy src/wikictl
```

Strict mode is enabled in `pyproject.toml`. Most third-party libraries
(rank_bm25, frontmatter, watchdog, markdown_it, mcp) have
`ignore_missing_imports = true` overrides.

## Submitting a contribution

1. **Open an issue first** for non-trivial changes. Saves rework if the
   approach isn't right.
2. **Branch from `main`.** Branch names: `feat/<thing>`, `fix/<thing>`,
   `docs/<thing>`, `test/<thing>`.
3. **Keep PRs focused.** One concern per PR. Drive-by formatting changes
   in a feature PR make review harder.
4. **Write or update tests** for any code change. Bug fix = regression
   test. New feature = positive test + a sad-path test.
5. **Update docs** if behaviour changes:
   - User-visible CLI change → `docs/cli-reference.md`
   - New MCP tool / param → `docs/mcp-integration.md`
   - New page type / convention → `docs/conventions.md` and
     `docs/examples.md`
   - Workflow change → `docs/workflows.md`
6. **Add a changelog entry** under `[Unreleased]` in `CHANGELOG.md`.
7. **Run the checks locally before pushing:**
   ```bash
   uv run pytest
   uv run mypy src/wikictl
   ```
8. **Commit message style:** short imperative subject (≤ 72 chars), then
   a body if it needs explanation. Conventional Commits prefixes
   (`feat:`, `fix:`, `docs:`, `test:`, `chore:`) are welcome but not
   required.

## Adding a new wikictl command

Three files always change:

1. `src/wikictl/cli.py` — add a `@app.command()` function with rich
   output. Reuse `_resolve_wiki()` for vault discovery and `WikiDirOpt`
   for the `--wiki-dir` flag.
2. `src/wikictl/mcp_server.py` — add a matching `@mcp.tool(name=_name(...))`
   wrapper that returns JSON-friendly dicts (`_serialize` handles
   dataclasses).
3. `tests/test_<module>.py` — happy path + at least one error case.

Then update:
- `docs/cli-reference.md` (full reference with examples)
- `docs/mcp-integration.md` (parameter schema)
- `README.md` command table
- The bundled `src/wikictl/templates/CLAUDE.md` if agents should use it
- `CHANGELOG.md`

## Adding a new tool integration

To support a new AI tool (say, `bigbrain-ai`):

1. Create `integrations/bigbrain/` with the config files the tool needs
   (rules/instructions, MCP config snippet, anything else).
2. Register it in `src/wikictl/install.py` under `INTEGRATIONS` so
   `wikictl install-integration bigbrain` works.
3. Write `docs/setup-bigbrain.md` following the structure of
   `setup-cursor.md` / `setup-copilot.md`.
4. Link it from `docs/index.md` and `docs/second-brain.md`.
5. Add a row to the README's Tool Support matrix.

## Code style

- Python ≥ 3.11 (uses `tomllib`, structural pattern matching is fine).
- Type hints on every public function and dataclass.
- `from __future__ import annotations` at the top of every module.
- Prefer dataclasses over dicts for return values from public APIs.
- One CLI command per file is overkill; group by feature.
- No emojis in code or docs unless explicitly requested.

## Reporting bugs

Use the GitHub issue tracker. Include:

- `wikictl --version`
- Python version, OS
- The exact command that failed
- Full output (not just the error line)
- Output of `wikictl status` if it touches your vault

## Reporting security issues

**Do not file public issues for security bugs.** See
[`SECURITY.md`](SECURITY.md) for responsible disclosure.

## Where to ask questions

- GitHub Discussions (once enabled): general questions, design ideas
- GitHub Issues: bugs and feature requests
- Pull requests welcome — even small ones.

Thanks again. The vault gets better with every contribution.
