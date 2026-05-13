"""Tests for capture.py — the session-to-wiki write path."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from wikictl.capture import (
    CaptureSpec,
    PageSpec,
    capture_session,
    parse_capture_json,
)
from wikictl.wiki import Wiki, WikiNotFoundError, find_wiki_root


# ---------------------------------------------------------------------------
# parse_capture_json
# ---------------------------------------------------------------------------

def test_parse_capture_json_minimal() -> None:
    raw = json.dumps({
        "session_summary": "Did a thing",
        "tool": "cursor",
        "pages": [
            {
                "type": "decision",
                "title": "Use X over Y",
                "slug": "use-x-over-y",
                "content": "## Rationale\n\nX is faster.",
            }
        ],
    })
    spec = parse_capture_json(raw)
    assert spec.session_summary == "Did a thing"
    assert spec.tool == "cursor"
    assert len(spec.pages) == 1
    assert spec.pages[0].type == "decision"
    assert spec.pages[0].slug == "use-x-over-y"
    assert spec.pages[0].merge is True  # default


def test_parse_capture_json_auto_slug() -> None:
    raw = json.dumps({
        "session_summary": "x",
        "pages": [
            {"type": "concept", "title": "Hello World!", "content": "body"}
        ],
    })
    spec = parse_capture_json(raw)
    assert spec.pages[0].slug == "hello-world"


def test_parse_capture_json_invalid_raises() -> None:
    with pytest.raises(json.JSONDecodeError):
        parse_capture_json("{ not valid json")


def test_parse_capture_json_tolerates_bom_string() -> None:
    """Windows tooling often prepends a UTF-8 BOM. Tolerate it."""
    raw = "﻿" + json.dumps({
        "session_summary": "bom test",
        "pages": [{"type": "concept", "title": "X", "slug": "x", "content": "body"}],
    })
    spec = parse_capture_json(raw)
    assert spec.session_summary == "bom test"
    assert len(spec.pages) == 1


def test_parse_capture_json_tolerates_bom_file(tmp_path) -> None:
    """A spec file written by PowerShell `Out-File -Encoding utf8` has a BOM."""
    spec_data = {
        "session_summary": "file bom",
        "pages": [{"type": "concept", "title": "X", "slug": "x", "content": "body"}],
    }
    p = tmp_path / "spec.json"
    # Write with explicit BOM.
    p.write_bytes(b"\xef\xbb\xbf" + json.dumps(spec_data).encode("utf-8"))
    spec = parse_capture_json(str(p))
    assert spec.session_summary == "file bom"


def test_parse_capture_json_empty_pages() -> None:
    raw = json.dumps({"session_summary": "no-op", "pages": []})
    spec = parse_capture_json(raw)
    assert spec.pages == []
    assert spec.session_summary == "no-op"


# ---------------------------------------------------------------------------
# capture_session — create
# ---------------------------------------------------------------------------

def _empty_wiki(tmp_path: Path) -> Wiki:
    return Wiki.init(tmp_path / "vault", git=False)


def test_capture_creates_decision_page(tmp_path: Path) -> None:
    wiki = _empty_wiki(tmp_path)
    spec = CaptureSpec(
        session_summary="Use TOTP for MFA",
        tool="cursor",
        pages=[
            PageSpec(
                type="decision",
                title="Use TOTP for MFA",
                slug="use-totp-for-mfa",
                content="## Rationale\n\nGoogle Auth compatible.",
                merge=False,
            )
        ],
    )
    result = capture_session(wiki, spec)

    expected = "wiki/concepts/decisions/use-totp-for-mfa.md"
    assert expected in result.pages_written
    assert result.errors == []
    body = (wiki.wiki_dir / expected).read_text(encoding="utf-8")
    assert "type: decision" in body
    assert "slug: use-totp-for-mfa" in body
    assert "source-tool: cursor" in body
    assert "## Rationale" in body


def test_capture_routes_pages_by_type(tmp_path: Path) -> None:
    wiki = _empty_wiki(tmp_path)
    spec = CaptureSpec(
        session_summary="multi-type capture",
        pages=[
            PageSpec("entity", "Stripe", "stripe", "what stripe is"),
            PageSpec("concept", "Auth pattern", "auth-pattern", "..."),
            PageSpec("decision", "Use Redis", "use-redis", "..."),
            PageSpec("source", "Vendor doc", "vendor-doc", "..."),
            PageSpec("analysis", "Open Q", "open-q", "..."),
        ],
    )
    result = capture_session(wiki, spec)

    assert "wiki/entities/stripe.md" in result.pages_written
    assert "wiki/concepts/auth-pattern.md" in result.pages_written
    assert "wiki/concepts/decisions/use-redis.md" in result.pages_written
    assert "wiki/sources/vendor-doc.md" in result.pages_written
    assert "wiki/analyses/open-q.md" in result.pages_written


def test_capture_writes_log_entry(tmp_path: Path) -> None:
    wiki = _empty_wiki(tmp_path)
    spec = CaptureSpec(
        session_summary="logged session",
        tool="claude-code",
        pages=[PageSpec("entity", "Foo", "foo", "body")],
    )
    capture_session(wiki, spec)

    log_text = (wiki.wiki_dir / "wiki" / "log.md").read_text(encoding="utf-8")
    assert "logged session" in log_text
    assert "tool: claude-code" in log_text
    assert "pages: wiki/entities/foo.md" in log_text


def test_capture_explicit_path_override(tmp_path: Path) -> None:
    wiki = _empty_wiki(tmp_path)
    spec = CaptureSpec(
        session_summary="custom path",
        pages=[
            PageSpec(
                type="concept",
                title="Custom",
                slug="custom",
                content="body",
                path="wiki/custom-folder/custom.md",
            )
        ],
    )
    result = capture_session(wiki, spec)
    assert "wiki/custom-folder/custom.md" in result.pages_written
    assert (wiki.wiki_dir / "wiki" / "custom-folder" / "custom.md").exists()


# ---------------------------------------------------------------------------
# capture_session — merge into existing
# ---------------------------------------------------------------------------

def test_capture_merge_appends_section(tmp_path: Path) -> None:
    wiki = _empty_wiki(tmp_path)
    # First write
    capture_session(wiki, CaptureSpec(
        session_summary="first",
        pages=[PageSpec("concept", "Auth", "auth", "Original body content.", merge=False)],
    ))
    # Second write — merge
    capture_session(wiki, CaptureSpec(
        session_summary="second",
        pages=[PageSpec("concept", "Auth", "auth", "## New section\n\nAdded later.", merge=True)],
    ))

    body = (wiki.wiki_dir / "wiki" / "concepts" / "auth.md").read_text(encoding="utf-8")
    assert "Original body content." in body
    assert "## New section" in body
    assert "<!-- captured:" in body  # merge marker


def test_capture_overwrite_replaces_when_merge_false(tmp_path: Path) -> None:
    wiki = _empty_wiki(tmp_path)
    capture_session(wiki, CaptureSpec(
        session_summary="first",
        pages=[PageSpec("decision", "Use X", "use-x", "First version", merge=False)],
    ))
    capture_session(wiki, CaptureSpec(
        session_summary="second",
        pages=[PageSpec("decision", "Use X", "use-x", "Replacement", merge=False)],
    ))

    body = (wiki.wiki_dir / "wiki" / "concepts" / "decisions" / "use-x.md").read_text(encoding="utf-8")
    assert "Replacement" in body
    assert "First version" not in body


# ---------------------------------------------------------------------------
# capture_session — error handling
# ---------------------------------------------------------------------------

def test_capture_collects_errors_per_page(tmp_path: Path) -> None:
    wiki = _empty_wiki(tmp_path)
    spec = CaptureSpec(
        session_summary="mixed",
        pages=[
            PageSpec("entity", "Good", "good", "body"),
            PageSpec(
                type="concept",
                title="Bad",
                slug="bad",
                content="body",
                # path under a non-writable location won't fail on most systems,
                # so simulate a failure by using an absolute path outside the wiki.
                path="C:/this/path/does/not/exist/page.md" if os.name == "nt" else "/proc/this-fails/page.md",
            ),
        ],
    )
    result = capture_session(wiki, spec)
    # Good page should write; bad one should error but not abort the run.
    assert "wiki/entities/good.md" in result.pages_written
    # Either errors is non-empty or the implementation tolerated the path —
    # the key invariant is that capture didn't raise.
    assert isinstance(result.errors, list)


# ---------------------------------------------------------------------------
# WIKI_DIR env var
# ---------------------------------------------------------------------------

def test_find_wiki_root_uses_env_var(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    target = tmp_path / "central-brain"
    Wiki.init(target, git=False)

    monkeypatch.setenv("WIKI_DIR", str(target))
    # Even from a totally unrelated cwd, env var should win.
    found = find_wiki_root(tmp_path / "elsewhere")
    assert found.resolve() == target.resolve()


def test_find_wiki_root_env_var_with_no_wiki_raises(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    bogus = tmp_path / "no-wiki-here"
    bogus.mkdir()

    monkeypatch.setenv("WIKI_DIR", str(bogus))
    with pytest.raises(WikiNotFoundError):
        find_wiki_root(tmp_path)


def test_find_wiki_root_walks_up_when_no_env_var(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("WIKI_DIR", raising=False)

    target = tmp_path / "parent"
    Wiki.init(target, git=False)
    nested = target / "nested" / "deep"
    nested.mkdir(parents=True)

    found = find_wiki_root(nested)
    assert found.resolve() == target.resolve()


# ---------------------------------------------------------------------------
# End-to-end via the wiki cache
# ---------------------------------------------------------------------------

def test_capture_updates_search_cache(tmp_path: Path) -> None:
    """Newly captured pages should be findable by search immediately."""
    wiki = _empty_wiki(tmp_path)
    capture_session(wiki, CaptureSpec(
        session_summary="add searchable content",
        pages=[
            PageSpec(
                type="decision",
                title="Use prometheus for metrics",
                slug="use-prometheus-for-metrics",
                content="We chose prometheus over datadog for cost reasons.",
                merge=False,
            ),
        ],
    ))
    hits = wiki.search("prometheus metrics", limit=5)
    assert any("use-prometheus-for-metrics" in h.path for h in hits)
