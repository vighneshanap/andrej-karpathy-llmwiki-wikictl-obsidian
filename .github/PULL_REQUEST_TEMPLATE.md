<!-- Thanks for contributing! A short, focused PR is much easier to review. -->

## What this PR does

A one-paragraph summary of the change. The "why" matters more than the "what".

## Type of change

- [ ] Bug fix (non-breaking)
- [ ] New feature (non-breaking)
- [ ] Breaking change (CLI flag rename, config schema, etc.)
- [ ] Documentation only
- [ ] Internal refactor / chore (no user-visible change)

## Linked issue

Fixes #<n> (or "no associated issue" if it's a small drive-by).

## How it was tested

- [ ] `pytest` passes locally
- [ ] `mypy src/wikictl` is clean
- [ ] Smoke-tested the affected command(s) manually
- [ ] Added a regression test for the bug being fixed
- [ ] Added positive + sad-path tests for the new feature

## Docs and changelog

- [ ] Updated `docs/cli-reference.md` if a CLI surface changed
- [ ] Updated `docs/mcp-integration.md` if an MCP tool changed
- [ ] Updated `README.md` command table if appropriate
- [ ] Added an entry to `CHANGELOG.md` under `[Unreleased]`
- [ ] Updated bundled `src/wikictl/templates/CLAUDE.md` if agents
  should know about this change

## Checklist

- [ ] I have read [`CONTRIBUTING.md`](../CONTRIBUTING.md)
- [ ] My code follows the project's style (type hints, dataclasses,
  no emojis)
- [ ] I have not committed secrets, large binaries, or my personal
  vault data
