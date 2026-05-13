"""Tests for the Obsidian integration helpers."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from wikictl import obsidian
from wikictl.capture import CaptureSpec, PageSpec, capture_session
from wikictl.wiki import Wiki


# ---------------------------------------------------------------------------
# URI generation
# ---------------------------------------------------------------------------

def test_open_uri_vault_only() -> None:
    uri = obsidian.open_uri("brain")
    assert uri == "obsidian://open?vault=brain"


def test_open_uri_with_file() -> None:
    uri = obsidian.open_uri("brain", "concepts/auth.md")
    # urlencode quotes the slash; both forms are accepted by Obsidian.
    assert uri.startswith("obsidian://open?")
    assert "vault=brain" in uri
    assert "file=concepts%2Fauth.md" in uri


def test_open_uri_encodes_spaces_in_vault_name() -> None:
    uri = obsidian.open_uri("My Brain", "x.md")
    # Spaces become %20 (urllib.parse.quote default).
    assert "vault=My%20Brain" in uri


def test_vault_name_falls_back_to_directory(tmp_path: Path) -> None:
    target = tmp_path / "my-brain"
    target.mkdir()
    assert obsidian.vault_name(target) == "my-brain"


def test_vault_name_override_wins(tmp_path: Path) -> None:
    target = tmp_path / "my-brain"
    target.mkdir()
    assert obsidian.vault_name(target, override="custom-name") == "custom-name"


# ---------------------------------------------------------------------------
# CLI detection (mocked)
# ---------------------------------------------------------------------------

def test_cli_available_no_obsidian_on_path(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "wikictl.obsidian.shutil.which", lambda name: None
    )
    assert obsidian.cli_available() is False


def test_cli_available_obsidian_present(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "wikictl.obsidian.shutil.which",
        lambda name: "/usr/local/bin/obsidian" if name == "obsidian" else None,
    )
    assert obsidian.cli_available() is True


def test_app_running_without_cli(monkeypatch: pytest.MonkeyPatch) -> None:
    """If the CLI isn't there, app_running should short-circuit to False
    without invoking subprocess."""
    monkeypatch.setattr("wikictl.obsidian.shutil.which", lambda name: None)
    # Sabotage subprocess.run so we'd notice if it were called.
    def boom(*a: object, **k: object) -> None:
        raise AssertionError("subprocess.run should not be called when CLI absent")
    monkeypatch.setattr("wikictl.obsidian.subprocess.run", boom)
    assert obsidian.app_running() is False


# ---------------------------------------------------------------------------
# open_in_obsidian — dry runs only (we never want to actually launch)
# ---------------------------------------------------------------------------

def test_open_in_obsidian_dry_run_uri_when_no_cli(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("wikictl.obsidian.shutil.which", lambda name: None)
    target = tmp_path / "vault"
    target.mkdir()
    result = obsidian.open_in_obsidian(target, "wiki/x.md", dry_run=True)
    assert result.method == "uri"
    assert result.target.startswith("obsidian://open?")
    assert "wiki%2Fx.md" in result.target or "wiki/x.md" in result.target
    assert result.launched is False


def test_open_in_obsidian_dry_run_cli_when_present(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        "wikictl.obsidian.shutil.which",
        lambda name: "/usr/local/bin/obsidian" if name == "obsidian" else None,
    )
    target = tmp_path / "vault"
    target.mkdir()
    result = obsidian.open_in_obsidian(
        target, "wiki/x.md", dry_run=True, prefer_cli=True
    )
    assert result.method == "cli"
    assert "obsidian read path=wiki/x.md" in result.target
    assert result.launched is False


def test_open_in_obsidian_uri_only_overrides_cli(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        "wikictl.obsidian.shutil.which", lambda name: "/usr/local/bin/obsidian"
    )
    target = tmp_path / "vault"
    target.mkdir()
    result = obsidian.open_in_obsidian(
        target, "wiki/x.md", dry_run=True, prefer_cli=False
    )
    assert result.method == "uri"


# ---------------------------------------------------------------------------
# reveal_in_obsidian — silent no-op when CLI/app unavailable
# ---------------------------------------------------------------------------

def test_reveal_silent_noop_no_cli(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("wikictl.obsidian.shutil.which", lambda name: None)
    target = tmp_path / "vault"
    target.mkdir()
    assert obsidian.reveal_in_obsidian(target, "wiki/x.md") is False


def test_reveal_silent_noop_app_not_running(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # CLI present but app probe fails.
    monkeypatch.setattr(
        "wikictl.obsidian.shutil.which", lambda name: "/usr/local/bin/obsidian"
    )
    monkeypatch.setattr("wikictl.obsidian.app_running", lambda: False)
    target = tmp_path / "vault"
    target.mkdir()
    assert obsidian.reveal_in_obsidian(target, "wiki/x.md") is False


# ---------------------------------------------------------------------------
# status_report
# ---------------------------------------------------------------------------

def test_status_report_no_cli(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("wikictl.obsidian.shutil.which", lambda name: None)
    target = tmp_path / "my-brain"
    target.mkdir()
    status = obsidian.status_report(target)
    assert status.cli_available is False
    assert status.cli_path is None
    assert status.app_running is False
    assert status.vault_name == "my-brain"
    assert status.sample_uri.startswith("obsidian://open?vault=my-brain")
    assert any("Obsidian CLI not on PATH" in n for n in status.notes)


def test_status_to_dict_round_trip(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("wikictl.obsidian.shutil.which", lambda name: None)
    target = tmp_path / "vault"
    target.mkdir()
    status = obsidian.status_report(target)
    d = obsidian.status_to_dict(status)
    # Should JSON-serialize cleanly (it's used by the MCP tool).
    json.dumps(d)
    assert d["cli_available"] is False
    assert d["vault_name"] == "vault"


# ---------------------------------------------------------------------------
# init --obsidian scaffolding
# ---------------------------------------------------------------------------

def test_init_with_obsidian_scaffolds_dotobsidian(tmp_path: Path) -> None:
    target = tmp_path / "brain"
    Wiki.init(target, git=False, obsidian=True)
    obsidian_dir = target / ".obsidian"
    assert obsidian_dir.is_dir()
    assert (obsidian_dir / "app.json").exists()
    assert (obsidian_dir / "appearance.json").exists()
    assert (obsidian_dir / "community-plugins.json").exists()
    assert (obsidian_dir / "core-plugins.json").exists()

    app = json.loads((obsidian_dir / "app.json").read_text(encoding="utf-8"))
    assert app["attachmentFolderPath"] == "raw/assets"
    assert ".wiki/" in app["userIgnoreFilters"]


def test_init_without_obsidian_skips_dotobsidian(tmp_path: Path) -> None:
    target = tmp_path / "plain"
    Wiki.init(target, git=False, obsidian=False)
    assert not (target / ".obsidian").exists()


def test_init_obsidian_updates_gitignore(tmp_path: Path) -> None:
    target = tmp_path / "brain"
    Wiki.init(target, git=False, obsidian=True)
    gitignore = (target / ".gitignore").read_text(encoding="utf-8")
    assert ".wiki/cache.db" in gitignore
    assert ".obsidian/workspace.json" in gitignore


# ---------------------------------------------------------------------------
# capture --reveal — exercises the full integration
# ---------------------------------------------------------------------------

def test_capture_reveal_flag_via_module(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """When CLI/app unavailable, reveal_in_obsidian returns False; capture
    itself must still succeed."""
    monkeypatch.setattr("wikictl.obsidian.shutil.which", lambda name: None)

    wiki = Wiki.init(tmp_path / "brain", git=False)
    spec = CaptureSpec(
        session_summary="reveal-test",
        tool="cursor",
        pages=[PageSpec("decision", "X", "x", "body")],
    )
    result = capture_session(wiki, spec)
    assert "wiki/concepts/decisions/x.md" in result.pages_written

    # Now confirm reveal_in_obsidian on the fresh page is a silent no-op.
    revealed = obsidian.reveal_in_obsidian(wiki.wiki_dir, result.pages_written[0])
    assert revealed is False


# ---------------------------------------------------------------------------
# config wiring
# ---------------------------------------------------------------------------

def test_config_loads_obsidian_section(tmp_path: Path) -> None:
    target = tmp_path / "brain"
    Wiki.init(target, git=False)
    # Default ObsidianConfig should be present.
    wiki = Wiki(target)
    assert wiki.config.obsidian.vault_name == ""
    assert wiki.config.obsidian.prefer_cli is True


def test_config_obsidian_overrides(tmp_path: Path) -> None:
    target = tmp_path / "brain"
    Wiki.init(target, git=False)
    cfg = target / ".wiki" / "config.toml"
    # Replace the default [obsidian] block with a customised one.
    text = cfg.read_text(encoding="utf-8")
    head, _sep, _tail = text.partition("[obsidian]")
    cfg.write_text(
        head
        + '[obsidian]\nvault_name = "my-vault"\nprefer_cli = false\n',
        encoding="utf-8",
    )
    wiki = Wiki(target)
    assert wiki.config.obsidian.vault_name == "my-vault"
    assert wiki.config.obsidian.prefer_cli is False
