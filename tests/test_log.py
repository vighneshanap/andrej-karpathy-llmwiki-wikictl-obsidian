from __future__ import annotations

from datetime import datetime
from pathlib import Path

from wikictl.log import append_entry, parse_log


def test_parse_log_entries() -> None:
    text = (
        "# Log\n\n"
        "## [2026-04-10 09:00] ingest | First\n"
        "Body line.\n"
        "- pages touched: a.md, b.md\n\n"
        "## [2026-04-11 10:00] lint | Second\n"
        "Another body.\n"
    )
    entries = parse_log(text)
    assert len(entries) == 2
    assert entries[0].kind == "ingest"
    assert entries[0].title == "First"
    assert entries[0].pages == ["a.md", "b.md"]
    assert entries[1].kind == "lint"


def test_append_entry(tmp_path: Path) -> None:
    log_path = tmp_path / "log.md"
    log_path.write_text("# Log\n", encoding="utf-8")
    entry = append_entry(
        log_path, kind="ingest", title="Test Title",
        pages=["x.md", "y.md"],
        now=datetime(2026, 4, 16, 14, 30),
    )
    content = log_path.read_text(encoding="utf-8")
    assert "## [2026-04-16 14:30] ingest | Test Title" in content
    assert "pages touched: x.md, y.md" in content
    assert entry.timestamp == "2026-04-16 14:30"
