"""Parse and append to the `log.md` file."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

# ## [2026-04-16 14:30] ingest | Acme Q3 Earnings Call
_ENTRY_HEADER_RE = re.compile(
    r"^##\s*\[(?P<ts>[^\]]+)\]\s*(?P<kind>[\w\-]+)(?:\s*\|\s*(?P<title>.+))?$"
)
_PAGES_RE = re.compile(r"-\s*pages touched:\s*(.+)$", re.IGNORECASE)


@dataclass
class LogEntry:
    timestamp: str
    kind: str
    title: str
    body: str
    pages: list[str]

    def parsed_dt(self) -> datetime | None:
        for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%d"):
            try:
                return datetime.strptime(self.timestamp, fmt)
            except ValueError:
                continue
        return None


def parse_log(text: str) -> list[LogEntry]:
    entries: list[LogEntry] = []
    lines = text.splitlines()
    current: LogEntry | None = None
    buf: list[str] = []

    def flush() -> None:
        nonlocal current, buf
        if current is not None:
            body = "\n".join(buf).strip()
            current.body = body
            # Extract pages line.
            for line in buf:
                m = _PAGES_RE.match(line.strip())
                if m:
                    current.pages = [
                        p.strip() for p in m.group(1).split(",") if p.strip()
                    ]
                    break
            entries.append(current)
        buf = []

    for line in lines:
        m = _ENTRY_HEADER_RE.match(line.strip())
        if m:
            flush()
            current = LogEntry(
                timestamp=m.group("ts").strip(),
                kind=m.group("kind").strip(),
                title=(m.group("title") or "").strip(),
                body="",
                pages=[],
            )
        else:
            if current is not None:
                buf.append(line)
    flush()
    return entries


def append_entry(
    log_path: Path,
    kind: str,
    title: str,
    *,
    body: str | None = None,
    pages: list[str] | None = None,
    now: datetime | None = None,
) -> LogEntry:
    now = now or datetime.now()
    ts = now.strftime("%Y-%m-%d %H:%M")
    pages = pages or []

    out: list[str] = []
    existing = log_path.read_text(encoding="utf-8") if log_path.exists() else ""
    if existing and not existing.endswith("\n"):
        existing += "\n"
    out.append(existing)
    out.append(f"\n## [{ts}] {kind} | {title}\n")
    if body:
        out.append(body.rstrip() + "\n")
    if pages:
        out.append(f"- pages touched: {', '.join(pages)}\n")
    log_path.write_text("".join(out), encoding="utf-8")
    return LogEntry(timestamp=ts, kind=kind, title=title, body=body or "", pages=pages)


def filter_entries(
    entries: list[LogEntry],
    *,
    tail: int | None = None,
    since: str | None = None,
    grep: str | None = None,
) -> list[LogEntry]:
    result = entries
    if since:
        since_dt = _try_parse_date(since)
        if since_dt is not None:
            result = [
                e for e in result
                if (e.parsed_dt() or datetime.min) >= since_dt
            ]
    if grep:
        pat = re.compile(grep, re.IGNORECASE)
        result = [
            e for e in result
            if pat.search(e.title) or pat.search(e.body) or pat.search(e.kind)
        ]
    if tail is not None and tail > 0:
        result = result[-tail:]
    return result


def _try_parse_date(s: str) -> datetime | None:
    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%d", "%Y/%m/%d"):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    return None
