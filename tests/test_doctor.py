"""Tests for the doctor module."""

from __future__ import annotations

from pathlib import Path

import pytest

from wikictl.doctor import (
    DoctorReport,
    report_to_dict,
    run_doctor,
)
from wikictl.wiki import Wiki


def test_doctor_basic_run_no_vault(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Doctor should produce a report even when there's no vault."""
    monkeypatch.delenv("WIKI_DIR", raising=False)
    monkeypatch.chdir(tmp_path)
    report = run_doctor(target=tmp_path)

    assert isinstance(report, DoctorReport)
    names = {c.name for c in report.checks}
    # All six checks should be present.
    assert "Python version" in names
    assert "wikictl install" in names
    assert "Vault" in names
    assert "MCP server" in names
    assert "Obsidian" in names
    assert "AI-tool integrations" in names


def test_doctor_reports_vault_when_present(tmp_path: Path) -> None:
    target = tmp_path / "brain"
    Wiki.init(target, git=False)
    report = run_doctor(wiki_root=target, target=tmp_path)

    vault_check = next(c for c in report.checks if c.name == "Vault")
    assert vault_check.status == "ok"
    assert "brain" in vault_check.summary or "brain" in str(target)


def test_doctor_serialises_to_dict(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("WIKI_DIR", raising=False)
    monkeypatch.chdir(tmp_path)
    report = run_doctor(target=tmp_path)
    d = report_to_dict(report)
    assert "checks" in d
    assert isinstance(d["checks"], list)
    assert "has_failures" in d
    assert "has_warnings" in d
    # Serializable (used by an MCP tool eventually).
    import json
    json.dumps(d)


def test_doctor_detects_integration_files(tmp_path: Path) -> None:
    # Create a fake .cursor/rules/wiki-brain.mdc to simulate Cursor wiring.
    (tmp_path / ".cursor" / "rules").mkdir(parents=True)
    (tmp_path / ".cursor" / "rules" / "wiki-brain.mdc").write_text(
        "stub", encoding="utf-8"
    )
    report = run_doctor(target=tmp_path)
    integ = next(c for c in report.checks if c.name == "AI-tool integrations")
    assert integ.status == "ok"
    assert any("Cursor" in line for line in integ.detail)


def test_doctor_no_integrations_when_target_empty(tmp_path: Path) -> None:
    report = run_doctor(target=tmp_path)
    integ = next(c for c in report.checks if c.name == "AI-tool integrations")
    assert integ.status == "info"
    assert "None detected" in integ.summary
