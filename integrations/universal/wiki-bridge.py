#!/usr/bin/env python3
"""wiki-bridge.py — convert any AI session transcript into wiki pages.

Uses the Claude API to extract decisions, concepts, and entities from
unstructured session text, then calls wikictl to persist them.

Requires:
    pip install anthropic          # Claude API client
    pip install wikictl            # or: pip install -e /path/to/wikictl

Usage:
    # From a saved transcript file:
    python wiki-bridge.py --from-file session.txt

    # From clipboard (Windows):
    Get-Clipboard | python wiki-bridge.py

    # From clipboard (Linux/Mac):
    xclip -o | python wiki-bridge.py
    pbpaste | python wiki-bridge.py

    # From a git diff (capture what changed in this commit):
    git diff HEAD~1 | python wiki-bridge.py --context "refactored auth"

    # Dry-run (print JSON without writing):
    python wiki-bridge.py --from-file session.txt --dry-run

Environment:
    ANTHROPIC_API_KEY   required — your Anthropic API key
    WIKI_DIR            optional — path to wiki root (defaults to cwd walk-up)
    WIKI_BRIDGE_MODEL   optional — Claude model to use (default: claude-3-5-haiku-20241022)
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import textwrap
from pathlib import Path


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

DEFAULT_MODEL = os.environ.get("WIKI_BRIDGE_MODEL", "claude-3-5-haiku-20241022")

EXTRACT_SYSTEM = textwrap.dedent("""
    You are a knowledge-extraction assistant for a personal wiki second brain.

    Your job: read an AI session transcript (code changes, chat, decisions,
    explanations) and extract durable knowledge worth persisting.

    Return ONLY a valid JSON object. No preamble, no explanation.

    Schema:
    {
      "session_summary": "one sentence describing what was accomplished",
      "tool": "copilot | cursor | antigravity | unknown",
      "log_kind": "capture | decision | ingest | review | investigation",
      "pages": [
        {
          "type": "entity | concept | decision | analysis",
          "title": "Human-readable title",
          "slug": "slug-format-title",
          "content": "## Section\\n\\nMarkdown body. Be specific to this project.",
          "tags": ["tag1", "tag2"],
          "sources": [],
          "merge": true
        }
      ]
    }

    Rules for extraction:
    - "decision": any non-obvious choice made (library, pattern, API design, config)
    - "concept": any domain term or architectural idea clarified or defined
    - "entity": any named service, team, system, tool, or API that appeared
    - "analysis": any investigation, open question, or finding that needs follow-up
    - Skip trivial implementation details that belong in code comments
    - Skip temporary debugging notes
    - Skip anything that will be wrong within 24 hours
    - One page per concept — do not combine multiple decisions in one page
    - Content must be specific to THIS project, not generic documentation
    - Wikilink related pages: [[concepts/auth-architecture|auth architecture]]
    - Keep content under 400 lines per page
    - Set merge=true if the concept likely already has a page (common entities)
    - Set merge=false for new decisions and new entities
""").strip()


# ---------------------------------------------------------------------------
# Core extraction
# ---------------------------------------------------------------------------

def extract_from_transcript(
    transcript: str,
    *,
    tool_hint: str = "unknown",
    context: str = "",
    model: str = DEFAULT_MODEL,
) -> dict:
    """Send transcript to Claude, get back a CaptureSpec dict."""
    try:
        import anthropic
    except ImportError:
        print(
            "ERROR: anthropic package not installed.\n"
            "Run: pip install anthropic",
            file=sys.stderr,
        )
        sys.exit(1)

    client = anthropic.Anthropic()

    user_content = []
    if context:
        user_content.append(f"Context: {context}\n\n")
    if tool_hint != "unknown":
        user_content.append(f"AI tool used: {tool_hint}\n\n")
    user_content.append("Session transcript:\n\n")
    user_content.append(transcript[:40000])  # stay within context window

    message = client.messages.create(
        model=model,
        max_tokens=4096,
        system=EXTRACT_SYSTEM,
        messages=[{"role": "user", "content": "".join(user_content)}],
    )

    raw = message.content[0].text.strip()

    # Strip markdown code fences if the model wrapped the JSON.
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    raw = raw.strip()

    return json.loads(raw)


# ---------------------------------------------------------------------------
# Wiki write
# ---------------------------------------------------------------------------

def write_to_wiki(spec_dict: dict, wiki_dir: str | None = None) -> None:
    """Call wikictl capture to persist the spec."""
    cmd = [sys.executable, "-m", "wikictl", "capture"]
    if wiki_dir:
        cmd += ["--wiki-dir", wiki_dir]

    spec_json = json.dumps(spec_dict)
    result = subprocess.run(
        cmd,
        input=spec_json,
        text=True,
        capture_output=False,
    )
    if result.returncode != 0:
        print(f"wikictl capture failed (exit {result.returncode})", file=sys.stderr)
        sys.exit(result.returncode)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Convert an AI session transcript into wiki pages via Claude API.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=textwrap.dedent("""
            Examples:
              python wiki-bridge.py --from-file copilot-session.txt
              git diff HEAD~1 | python wiki-bridge.py --context "added payment flow"
              python wiki-bridge.py --from-file session.txt --dry-run --pretty
        """),
    )
    p.add_argument(
        "--from-file", metavar="FILE",
        help="Read transcript from this file (default: read from stdin)",
    )
    p.add_argument(
        "--tool", default="unknown",
        choices=["copilot", "cursor", "antigravity", "claude-code", "unknown"],
        help="Which AI tool produced the transcript (default: unknown)",
    )
    p.add_argument(
        "--context", default="",
        metavar="TEXT",
        help="One-line description of what this session was about",
    )
    p.add_argument(
        "--wiki-dir", metavar="DIR",
        default=os.environ.get("WIKI_DIR"),
        help="Wiki root directory (default: $WIKI_DIR or walk up from cwd)",
    )
    p.add_argument(
        "--model", default=DEFAULT_MODEL,
        help=f"Claude model to use (default: {DEFAULT_MODEL})",
    )
    p.add_argument(
        "--dry-run", action="store_true",
        help="Print the extracted JSON without writing to wiki",
    )
    p.add_argument(
        "--pretty", action="store_true",
        help="Pretty-print the JSON output (useful with --dry-run)",
    )
    p.add_argument(
        "--output-json", metavar="FILE",
        help="Also save the extracted JSON to this file",
    )
    return p


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    # Check API key early.
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print(
            "ERROR: ANTHROPIC_API_KEY not set.\n"
            "Export it: set ANTHROPIC_API_KEY=sk-ant-...",
            file=sys.stderr,
        )
        sys.exit(1)

    # Read transcript.
    if args.from_file:
        transcript = Path(args.from_file).read_text(encoding="utf-8", errors="ignore")
        print(f"Reading transcript from {args.from_file} ({len(transcript):,} chars)…",
              file=sys.stderr)
    else:
        if sys.stdin.isatty():
            print("Paste transcript then press Ctrl+D (Unix) or Ctrl+Z (Windows):",
                  file=sys.stderr)
        transcript = sys.stdin.read()

    if not transcript.strip():
        print("ERROR: empty transcript", file=sys.stderr)
        sys.exit(1)

    # Extract via Claude.
    print(f"Extracting knowledge with {args.model}…", file=sys.stderr)
    try:
        spec = extract_from_transcript(
            transcript,
            tool_hint=args.tool,
            context=args.context,
            model=args.model,
        )
    except json.JSONDecodeError as exc:
        print(f"ERROR: Claude returned invalid JSON: {exc}", file=sys.stderr)
        sys.exit(1)
    except Exception as exc:
        print(f"ERROR: extraction failed: {exc}", file=sys.stderr)
        sys.exit(1)

    pages = spec.get("pages", [])
    print(
        f"Extracted: {len(pages)} page(s) — "
        f"{spec.get('session_summary', '(no summary)')}",
        file=sys.stderr,
    )

    # Optionally save JSON.
    if args.output_json:
        Path(args.output_json).write_text(
            json.dumps(spec, indent=2), encoding="utf-8"
        )
        print(f"Saved JSON to {args.output_json}", file=sys.stderr)

    # Dry run.
    if args.dry_run:
        indent = 2 if args.pretty else None
        print(json.dumps(spec, indent=indent))
        return

    # Write to wiki.
    print("Writing to wiki…", file=sys.stderr)
    write_to_wiki(spec, wiki_dir=args.wiki_dir)
    print("Done.", file=sys.stderr)


if __name__ == "__main__":
    main()
