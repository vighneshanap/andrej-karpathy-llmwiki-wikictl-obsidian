# Security Policy

## Supported versions

`wikictl` is pre-1.0; only the latest release (currently `0.1.x`)
receives security fixes. Once a stable major version is published, the
matrix here will be expanded.

| Version | Supported |
|---------|-----------|
| 0.1.x   | yes       |
| < 0.1.0 | no        |

## Threat model — short version

`wikictl` is a **local-first** developer tool:

- It runs on your machine.
- It reads and writes a directory of markdown files you control.
- It exposes an MCP server over stdio (no network sockets).
- It does not call any external API on its own. (`wiki-bridge.py`, an
  optional script under `integrations/universal/`, calls the Anthropic
  API only when you explicitly invoke it with `ANTHROPIC_API_KEY`.)

Because of that, the realistic attack surface is small. The things we
care about most:

1. **Malicious wiki content** — a hand-crafted markdown page or
   `.wiki/config.toml` that crashes, hangs, or escapes the vault root.
2. **Path-traversal in `wikictl open` / `wikictl capture`** — input
   that should write inside the vault but escapes via `../`.
3. **Code execution from frontmatter / wikilinks** — there shouldn't be
   any (we only parse data, never `eval` it), but a regression here
   would matter.
4. **MCP server input handling** — JSON RPC parsed from a hostile
   client (unlikely in practice — your IDE spawns it — but worth
   guarding).

## Reporting a vulnerability

**Please do not file public issues for security bugs.** Instead:

- **Email:** the project maintainer's GitHub address —
  `vighneshanap` on GitHub. (You can reach them via the email on the
  GitHub profile, or via a private security advisory through GitHub:
  https://github.com/vighneshanap/wikictl/security/advisories/new)
- **Subject line:** `[wikictl security] <short description>`

Please include:

- A description of the issue and its impact
- Reproduction steps (a minimal `.wiki/`, a malicious payload, etc.)
- Affected versions
- Any suggested mitigation

## What to expect

- **Acknowledgement** within 7 days.
- An initial **assessment** (severity, scope, fix plan) within 14 days.
- A **fix and coordinated disclosure** typically within 30 days for
  high-severity issues; longer if the fix needs design discussion.

If you do not get an acknowledgement within 7 days, please follow up
through GitHub Security Advisories — the email may have been missed.

Reporters who responsibly disclose security issues will be credited in
the release notes (with permission) and in the project's
[`CHANGELOG.md`](CHANGELOG.md) under the `Security` heading.
