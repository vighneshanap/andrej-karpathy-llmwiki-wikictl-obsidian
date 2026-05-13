"""Typer-based CLI — thin wrappers around Wiki methods."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table
from rich.tree import Tree

from wikictl.wiki import Wiki, WikiNotFoundError, find_wiki_root

app = typer.Typer(
    help="Maintain an LLM-curated markdown wiki.",
    no_args_is_help=True,
    add_completion=False,
)
console = Console()
err = Console(stderr=True)


def _resolve_wiki(wiki_dir: Path | None) -> Wiki:
    start = wiki_dir or Path.cwd()
    try:
        root = find_wiki_root(start)
    except WikiNotFoundError as e:
        err.print(f"[red]{e}[/red]")
        raise typer.Exit(code=1)
    return Wiki(root)


WikiDirOpt = typer.Option(
    None, "--wiki-dir", "-d",
    help="Wiki root. Defaults to walking up from cwd to find .wiki/.",
)


# ---------------------------------------------------------------------------
# init
# ---------------------------------------------------------------------------
@app.command()
def init(
    path: Path = typer.Argument(..., help="Path where the wiki will be created."),
    no_git: bool = typer.Option(False, "--no-git", help="Skip `git init`."),
    obsidian: bool = typer.Option(
        False, "--obsidian",
        help="Also scaffold a sensible .obsidian/ config so the vault "
             "opens cleanly in Obsidian (hides .wiki/ and raw/assets, "
             "sets attachment folder).",
    ),
) -> None:
    """Scaffold a new wiki directory."""
    wiki = Wiki.init(path, git=not no_git, obsidian=obsidian)
    console.print(f"[green]Initialized wiki at[/green] {wiki.wiki_dir}")
    if obsidian:
        console.print(
            "[green]Wrote .obsidian/ config[/green] — vault is ready for Obsidian."
        )
    console.print("Next steps:")
    console.print("  1. Drop sources into [cyan]raw/[/cyan]")
    console.print("  2. In Claude Code, ask the agent to ingest them "
                  "(it will read [cyan]CLAUDE.md[/cyan]).")
    console.print("  3. Ask questions against the wiki with `wikictl search`.")
    if obsidian:
        console.print("  4. Open the vault in Obsidian: "
                      "[cyan]wikictl open[/cyan]")


# ---------------------------------------------------------------------------
# status
# ---------------------------------------------------------------------------
@app.command()
def status(wiki_dir: Optional[Path] = WikiDirOpt) -> None:
    """Show wiki stats."""
    wiki = _resolve_wiki(wiki_dir)
    info = wiki.status()
    table = Table(title=f"Wiki: {info.wiki_dir}", show_header=False)
    table.add_column("Field"); table.add_column("Value")
    for t, n in sorted(info.page_counts.items()):
        table.add_row(f"pages ({t})", str(n))
    table.add_row("sources", str(info.source_count))
    table.add_row("raw files (total)", str(info.raw_total))
    table.add_row("raw ingested", str(info.raw_ingested))
    table.add_row("raw pending", str(info.raw_pending))
    table.add_row("orphans", str(info.orphan_count))
    table.add_row("contradictions", str(info.contradiction_count))
    table.add_row("stale", str(info.stale_count))
    table.add_row("last ingest", info.last_ingest or "—")
    console.print(table)


# ---------------------------------------------------------------------------
# index
# ---------------------------------------------------------------------------
@app.command(name="index")
def cmd_index(wiki_dir: Optional[Path] = WikiDirOpt) -> None:
    """Regenerate wiki/index.md."""
    wiki = _resolve_wiki(wiki_dir)
    path = wiki.index()
    console.print(f"[green]Wrote[/green] {path.relative_to(wiki.wiki_dir)}")


# ---------------------------------------------------------------------------
# search
# ---------------------------------------------------------------------------
@app.command()
def search(
    query: str = typer.Argument(..., help="Search query."),
    type_filter: Optional[str] = typer.Option(
        None, "--type", help="Restrict to a page type."
    ),
    limit: int = typer.Option(10, "--limit", help="Max hits."),
    include_raw: bool = typer.Option(
        False, "--include-raw", help="Also search raw sources."
    ),
    wiki_dir: Optional[Path] = WikiDirOpt,
) -> None:
    """BM25 search over wiki pages."""
    wiki = _resolve_wiki(wiki_dir)
    hits = wiki.search(query, type_filter=type_filter, limit=limit, include_raw=include_raw)
    if not hits:
        console.print("[yellow]No results.[/yellow]")
        return
    table = Table(show_lines=False)
    table.add_column("Score", justify="right", style="cyan")
    table.add_column("Type")
    table.add_column("Path", style="bold")
    table.add_column("Snippet", overflow="fold")
    for h in hits:
        table.add_row(f"{h.score:.2f}", h.type or "-", h.path, h.snippet)
    console.print(table)


# ---------------------------------------------------------------------------
# affected
# ---------------------------------------------------------------------------
@app.command()
def affected(
    source_path: Path = typer.Argument(..., help="Path to a raw source file."),
    limit: int = typer.Option(20, "--limit"),
    wiki_dir: Optional[Path] = WikiDirOpt,
) -> None:
    """List wiki pages likely affected by a new raw source."""
    wiki = _resolve_wiki(wiki_dir)
    hits = wiki.affected(source_path, limit=limit)
    if not hits:
        console.print("[yellow]No affected pages found "
                      "(empty wiki or no textual overlap).[/yellow]")
        return
    table = Table()
    table.add_column("Score", justify="right", style="cyan")
    table.add_column("Path", style="bold")
    table.add_column("Type")
    table.add_column("Reason", overflow="fold")
    for h in hits:
        table.add_row(f"{h.score:.2f}", h.path, h.type or "-", h.reason)
    console.print(table)


# ---------------------------------------------------------------------------
# backlinks
# ---------------------------------------------------------------------------
@app.command()
def backlinks(
    page: str = typer.Argument(..., help="Wiki page (path or slug)."),
    wiki_dir: Optional[Path] = WikiDirOpt,
) -> None:
    """List pages that link to the given page."""
    wiki = _resolve_wiki(wiki_dir)
    rows = wiki.backlinks(page)
    if not rows:
        console.print("[yellow]No backlinks.[/yellow]")
        return
    table = Table()
    table.add_column("Source", style="bold")
    table.add_column("Line", justify="right")
    table.add_column("Raw target")
    for r in rows:
        table.add_row(str(r["source_path"]), str(r["line"]), str(r["target_raw"]))
    console.print(table)


# ---------------------------------------------------------------------------
# orphans
# ---------------------------------------------------------------------------
@app.command()
def orphans(wiki_dir: Optional[Path] = WikiDirOpt) -> None:
    """Pages with zero inbound wikilinks."""
    wiki = _resolve_wiki(wiki_dir)
    rows = wiki.orphans()
    if not rows:
        console.print("[green]No orphans.[/green]")
        return
    table = Table()
    table.add_column("Path", style="bold")
    table.add_column("Type"); table.add_column("Title")
    for r in rows:
        table.add_row(r.path, r.type or "-", r.title)
    console.print(table)


# ---------------------------------------------------------------------------
# graph
# ---------------------------------------------------------------------------
@app.command()
def graph(
    page: str = typer.Argument(..., help="Wiki page (path or slug)."),
    depth: int = typer.Option(1, "--depth", "-n"),
    wiki_dir: Optional[Path] = WikiDirOpt,
) -> None:
    """Print the local link neighborhood of a page."""
    wiki = _resolve_wiki(wiki_dir)
    nodes = wiki.neighborhood(page, depth=depth)
    root = next(iter(nodes))
    tree = Tree(f"[bold]{root}[/bold] ({nodes[root].title})")

    def build(parent_tree: Tree, path: str, seen: set[str], remaining: int) -> None:
        node = nodes.get(path)
        if node is None or remaining <= 0:
            return
        out = parent_tree.add(f"→ outbound ({len(node.outbound)})")
        for t in node.outbound:
            child = out.add(f"[cyan]{t}[/cyan]")
            if t not in seen:
                seen.add(t)
                build(child, t, seen, remaining - 1)
        inb = parent_tree.add(f"← inbound ({len(node.inbound)})")
        for s in node.inbound:
            inb.add(f"[magenta]{s}[/magenta]")

    build(tree, root, {root}, depth)
    console.print(tree)


# ---------------------------------------------------------------------------
# contradictions
# ---------------------------------------------------------------------------
@app.command()
def contradictions(wiki_dir: Optional[Path] = WikiDirOpt) -> None:
    """List contradiction markers in the wiki."""
    wiki = _resolve_wiki(wiki_dir)
    rows = wiki.contradictions()
    if not rows:
        console.print("[green]No contradictions flagged.[/green]")
        return
    for r in rows:
        console.print(f"[bold]{r['path']}:{r['line']}[/bold]")
        console.print(f"  {r['text']}")
        console.print(f"  [dim]{r['context']}[/dim]\n")


# ---------------------------------------------------------------------------
# uncited
# ---------------------------------------------------------------------------
@app.command()
def uncited(wiki_dir: Optional[Path] = WikiDirOpt) -> None:
    """Flag claim-like sentences without nearby citations."""
    wiki = _resolve_wiki(wiki_dir)
    rows = wiki.uncited()
    if not rows:
        console.print("[green]No uncited claims flagged.[/green]")
        return
    table = Table()
    table.add_column("Path", style="bold"); table.add_column("Line"); table.add_column("Sentence", overflow="fold")
    for r in rows:
        table.add_row(r["path"], str(r["line"]), r["sentence"])
    console.print(table)


# ---------------------------------------------------------------------------
# log
# ---------------------------------------------------------------------------
@app.command()
def log(
    tail: Optional[int] = typer.Option(None, "--tail", "-n"),
    since: Optional[str] = typer.Option(None, "--since"),
    grep: Optional[str] = typer.Option(None, "--grep"),
    wiki_dir: Optional[Path] = WikiDirOpt,
) -> None:
    """Read log.md entries."""
    wiki = _resolve_wiki(wiki_dir)
    entries = wiki.log(tail=tail, since=since, grep=grep)
    if not entries:
        console.print("[yellow]No entries.[/yellow]")
        return
    for e in entries:
        console.print(f"[bold cyan]## [{e.timestamp}] {e.kind}[/bold cyan] | {e.title}")
        if e.body:
            for ln in e.body.splitlines():
                console.print(f"  {ln}")
        console.print()


@app.command(name="log-append")
def log_append(
    kind: str = typer.Argument(...),
    title: str = typer.Argument(...),
    pages: Optional[str] = typer.Option(None, "--pages"),
    body: Optional[str] = typer.Option(None, "--body"),
    wiki_dir: Optional[Path] = WikiDirOpt,
) -> None:
    """Append a structured entry to log.md."""
    wiki = _resolve_wiki(wiki_dir)
    page_list = [p.strip() for p in (pages or "").split(",") if p.strip()]
    entry = wiki.log_append(kind, title, body=body, pages=page_list or None)
    console.print(
        f"[green]Appended[/green] [bold]{entry.timestamp}[/bold] "
        f"{entry.kind} | {entry.title}"
    )


# ---------------------------------------------------------------------------
# lint
# ---------------------------------------------------------------------------
@app.command()
def lint(wiki_dir: Optional[Path] = WikiDirOpt) -> None:
    """Run all health checks."""
    wiki = _resolve_wiki(wiki_dir)
    report = wiki.lint()
    summary = report.summary()
    if not report.issues:
        console.print("[green]Clean. No issues found.[/green]")
        return
    summary_line = ", ".join(f"{k}={v}" for k, v in sorted(summary.items()))
    console.print(f"[bold]Lint report:[/bold] {summary_line}\n")
    for kind, issues in sorted(report.by_kind().items()):
        console.print(f"[bold cyan]{kind}[/bold cyan] ({len(issues)})")
        for i in issues[:50]:
            loc = f"{i.path}:{i.line}" if i.line else i.path
            console.print(f"  - {loc} — {i.message}")
        if len(issues) > 50:
            console.print(f"  … {len(issues) - 50} more")
        console.print()


# ---------------------------------------------------------------------------
# reindex
# ---------------------------------------------------------------------------
@app.command()
def reindex(wiki_dir: Optional[Path] = WikiDirOpt) -> None:
    """Rebuild the SQLite cache from scratch."""
    wiki = _resolve_wiki(wiki_dir)
    stats = wiki.reindex()
    console.print(
        f"[green]Reindexed[/green] pages={stats['pages']} "
        f"links={stats['links']} raw_sources={stats['raw_sources']}"
    )


# ---------------------------------------------------------------------------
# watch
# ---------------------------------------------------------------------------
@app.command()
def watch(wiki_dir: Optional[Path] = WikiDirOpt) -> None:
    """Watch the wiki for changes and keep the cache fresh."""
    from wikictl.watch import watch_wiki
    wiki = _resolve_wiki(wiki_dir)
    console.print(f"[cyan]Watching[/cyan] {wiki.wiki_dir}  (Ctrl+C to stop)")
    watch_wiki(wiki)


# ---------------------------------------------------------------------------
# capture
# ---------------------------------------------------------------------------
@app.command()
def capture(
    spec_json: Optional[str] = typer.Argument(
        None,
        help="JSON string or path to .json file describing pages to write. "
             "Reads from stdin if omitted.",
    ),
    reveal: bool = typer.Option(
        False, "--reveal",
        help="After capturing, focus the first newly-written page in Obsidian "
             "(if the official Obsidian CLI is installed and the app is running). "
             "Silent no-op otherwise.",
    ),
    wiki_dir: Optional[Path] = WikiDirOpt,
) -> None:
    """Persist an AI session into the wiki (create/update pages + log entry).

    \b
    The JSON spec format:
      {
        "session_summary": "Decided to use RS256 for JWT signing",
        "tool": "cursor",
        "log_kind": "decision",
        "pages": [
          {
            "type": "decision",
            "title": "Use RS256 for JWT",
            "slug": "use-rs256-for-jwt",
            "content": "## Rationale\\n\\nRS256 allows public-key verification...",
            "tags": ["auth", "jwt"]
          }
        ]
      }
    """
    import sys
    from wikictl.capture import parse_capture_json, capture_session

    if spec_json is None:
        if sys.stdin.isatty():
            err.print("[yellow]Paste JSON spec then press Ctrl+D (Unix) or Ctrl+Z (Windows):[/yellow]")
        spec_json = sys.stdin.read()

    try:
        spec = parse_capture_json(spec_json)
    except Exception as exc:
        err.print(f"[red]Invalid capture spec: {exc}[/red]")
        raise typer.Exit(code=1)

    wiki = _resolve_wiki(wiki_dir)
    result = capture_session(wiki, spec)

    if result.pages_written:
        console.print(f"[green]Created:[/green] {', '.join(result.pages_written)}")
    if result.pages_updated:
        console.print(f"[cyan]Updated:[/cyan] {', '.join(result.pages_updated)}")
    if result.errors:
        for e in result.errors:
            err.print(f"[red]Error:[/red] {e}")
    console.print(f"[dim]{result.log_entry}[/dim]")

    if reveal:
        from wikictl.obsidian import reveal_in_obsidian
        first = (result.pages_written or result.pages_updated)
        if first:
            ok = reveal_in_obsidian(
                wiki.wiki_dir,
                first[0],
                vault_override=wiki.config.obsidian.vault_name or None,
            )
            if ok:
                console.print(
                    f"[dim]Revealed {first[0]} in Obsidian.[/dim]"
                )
            else:
                console.print(
                    "[dim]--reveal was set but Obsidian CLI / app isn't "
                    "available — skipped.[/dim]"
                )


# ---------------------------------------------------------------------------
# open
# ---------------------------------------------------------------------------
@app.command(name="open")
def open_cmd(
    page: Optional[str] = typer.Argument(
        None,
        help="Page to open (path like 'concepts/auth' or slug like 'auth'). "
             "Omit to open the vault root.",
    ),
    vault: Optional[str] = typer.Option(
        None, "--vault",
        help="Override the Obsidian vault name (default: vault directory name).",
    ),
    print_only: bool = typer.Option(
        False, "--print",
        help="Print the URI/command without launching anything.",
    ),
    uri_only: bool = typer.Option(
        False, "--uri-only",
        help="Force the obsidian:// URI scheme even if the Obsidian CLI is available.",
    ),
    wiki_dir: Optional[Path] = WikiDirOpt,
) -> None:
    """Open a page (or the vault) in Obsidian.

    \b
    Two-tier launch strategy:
      1. If the official `obsidian` CLI is on PATH → uses `obsidian read path=...`
         (clean cross-platform, focuses the page in the running app).
      2. Otherwise → falls back to the obsidian:// URI scheme.

    Pass --uri-only to force the URI scheme; pass --print to just see what
    would happen without launching anything.
    """
    from wikictl.obsidian import open_in_obsidian

    wiki = _resolve_wiki(wiki_dir)

    page_rel: Optional[str] = None
    if page:
        # Resolve slug-or-path to a real wiki path.
        page_rel = wiki._resolve_page_path(page)
        # Sanity-check that the path actually exists; warn if not.
        if not (wiki.wiki_dir / page_rel).exists():
            err.print(
                f"[yellow]Warning:[/yellow] '{page}' didn't resolve to a known "
                f"wiki page (tried '{page_rel}'). Opening vault root instead."
            )
            page_rel = None

    result = open_in_obsidian(
        wiki.wiki_dir,
        page_rel,
        vault_override=vault or wiki.config.obsidian.vault_name or None,
        prefer_cli=not uri_only,
        dry_run=print_only,
    )

    method_label = {
        "cli": "Obsidian CLI",
        "uri": "obsidian:// URI",
        "noop": "no-op",
    }.get(result.method, result.method)

    if print_only:
        console.print(f"[bold]{method_label}[/bold]: {result.target}")
        return

    if result.launched:
        console.print(f"[green]Opened via {method_label}.[/green]")
    else:
        msg = f"[red]Could not launch Obsidian.[/red] ({result.method})"
        if result.error:
            msg += f"\n  {result.error}"
        err.print(msg)
        raise typer.Exit(code=1)


# ---------------------------------------------------------------------------
# obsidian-status
# ---------------------------------------------------------------------------
@app.command(name="obsidian-status")
def obsidian_status_cmd(
    vault: Optional[str] = typer.Option(
        None, "--vault",
        help="Override the vault name used in the sample URI.",
    ),
    wiki_dir: Optional[Path] = WikiDirOpt,
) -> None:
    """Report Obsidian CLI presence, app status, and the URI we'd generate."""
    from wikictl.obsidian import status_report

    wiki = _resolve_wiki(wiki_dir)
    status = status_report(
        wiki.wiki_dir,
        vault_override=vault or wiki.config.obsidian.vault_name or None,
    )

    table = Table(show_header=False, title="Obsidian status")
    table.add_column("Field", style="bold")
    table.add_column("Value")
    table.add_row("Obsidian CLI on PATH", "yes" if status.cli_available else "no")
    if status.cli_path:
        table.add_row("CLI path", status.cli_path)
    table.add_row("App running", "yes" if status.app_running else "no")
    table.add_row("Vault name", status.vault_name)
    table.add_row("Sample URI", status.sample_uri)
    console.print(table)

    for note in status.notes:
        console.print(f"\n[dim]{note}[/dim]")


# ---------------------------------------------------------------------------
# doctor
# ---------------------------------------------------------------------------
@app.command()
def doctor(
    wiki_dir: Optional[Path] = WikiDirOpt,
    target: Optional[Path] = typer.Option(
        None, "--target",
        help="Directory to probe for AI-tool integrations (default: cwd).",
    ),
) -> None:
    """Comprehensive setup checker — what's working, what's missing.

    Reports Python version, wikictl install path, vault status, MCP server
    health, Obsidian CLI / app status, and which AI-tool integrations are
    wired up in the current project.
    """
    from wikictl.doctor import run_doctor

    report = run_doctor(wiki_root=wiki_dir, target=target)

    icon = {"ok": "[green]ok  [/green]",
            "warn": "[yellow]warn[/yellow]",
            "fail": "[red]fail[/red]",
            "info": "[cyan]info[/cyan]"}

    for c in report.checks:
        console.print(f"{icon.get(c.status, c.status)}  [bold]{c.name}[/bold]: {c.summary}")
        for line in c.detail:
            console.print(f"        [dim]{line}[/dim]")

    console.print()
    if report.has_failures:
        console.print("[red]One or more checks failed.[/red] Fix above before continuing.")
        raise typer.Exit(code=1)
    if report.has_warnings:
        console.print("[yellow]Some warnings — review above.[/yellow]")
    else:
        console.print("[green]All clear.[/green]")


# ---------------------------------------------------------------------------
# install-integration
# ---------------------------------------------------------------------------
@app.command(name="install-integration")
def install_integration_cmd(
    tool: str = typer.Argument(
        ...,
        help="Tool to install integration for: cursor, cursor-hybrid, "
             "copilot, antigravity, claude-code. "
             "Pass 'all' to install several at once. "
             "Pass 'list' to see all available integrations.",
    ),
    target: Path = typer.Option(
        Path.cwd(), "--target", "-t",
        help="Project root to install into (default: current directory).",
    ),
    overwrite: bool = typer.Option(
        False, "--overwrite",
        help="Overwrite existing files. Without this, existing files are skipped.",
    ),
    tools: Optional[str] = typer.Option(
        None, "--tools",
        help="Comma-separated list to use with 'all' (e.g. cursor,copilot,claude-code). "
             "Defaults to: cursor,copilot,claude-code,antigravity.",
    ),
) -> None:
    """Copy integration files (rules, instructions, tasks) into a project.

    \b
    Examples:
      wikictl install-integration cursor
      wikictl install-integration cursor-hybrid --target C:/projects/my-app
      wikictl install-integration copilot --overwrite
      wikictl install-integration all
      wikictl install-integration all --tools cursor,copilot
      wikictl install-integration list
    """
    from wikictl.install import (
        install_integration,
        list_integrations,
    )

    if tool == "list":
        table = Table(title="Available integrations")
        table.add_column("Name", style="bold cyan")
        table.add_column("Title")
        table.add_column("Files")
        for name, integ in sorted(list_integrations().items()):
            table.add_row(
                name,
                integ.title,
                str(len(integ.files)) + (" file" if len(integ.files) == 1 else " files"),
            )
        console.print(table)
        console.print("\nUse: [cyan]wikictl install-integration <name>[/cyan]")
        return

    if tool == "all":
        default = "cursor,copilot,claude-code,antigravity"
        names = [t.strip() for t in (tools or default).split(",") if t.strip()]
        any_failed = False
        for name in names:
            console.print(f"\n[bold cyan]==> {name}[/bold cyan]")
            try:
                result = install_integration(name, target, overwrite=overwrite)
            except KeyError as e:
                err.print(f"  [red]{e}[/red]")
                any_failed = True
                continue
            except RuntimeError as e:
                err.print(f"  [red]{e}[/red]")
                any_failed = True
                continue
            for f in result["installed"]:
                console.print(f"  [green]+[/green] {f}")
            for f in result["skipped"]:
                console.print(f"  [yellow]~[/yellow] {f}")
            for e in result["errors"]:
                console.print(f"  [red]![/red] {e}")
        console.print()
        if any_failed:
            raise typer.Exit(code=1)
        console.print(
            f"[green]Done.[/green] Installed {len(names)} integration(s) "
            f"into {target.resolve()}."
        )
        return

    try:
        result = install_integration(tool, target, overwrite=overwrite)
    except KeyError as e:
        err.print(f"[red]{e}[/red]")
        raise typer.Exit(code=1)
    except RuntimeError as e:
        err.print(f"[red]{e}[/red]")
        raise typer.Exit(code=1)

    console.print(f"[bold]{result['integration'].title}[/bold]")
    console.print(f"Target: {target.resolve()}\n")

    if result["installed"]:
        console.print("[green]Installed:[/green]")
        for f in result["installed"]:
            console.print(f"  + {f}")
    if result["skipped"]:
        console.print("\n[yellow]Skipped:[/yellow]")
        for f in result["skipped"]:
            console.print(f"  ~ {f}")
    if result["errors"]:
        console.print("\n[red]Errors:[/red]")
        for e in result["errors"]:
            console.print(f"  ! {e}")

    if result["integration"].notes:
        console.print("\n[bold cyan]Next steps:[/bold cyan]")
        for n in result["integration"].notes:
            console.print(f"  - {n}")


# ---------------------------------------------------------------------------
# mcp-config
# ---------------------------------------------------------------------------
@app.command(name="mcp-config")
def mcp_config_cmd(
    client: str = typer.Argument(
        ...,
        help="Target client: claude-code, claude-desktop, cursor, antigravity. "
             "Pass 'list' to see all.",
    ),
    pattern: str = typer.Option(
        "centralised", "--pattern", "-p",
        help="Vault pattern: per-project, centralised, hybrid.",
    ),
    wiki_dir: Optional[Path] = WikiDirOpt,
) -> None:
    """Print a ready-to-paste MCP config snippet for an AI tool.

    \b
    Examples:
      wikictl mcp-config cursor
      wikictl mcp-config cursor --pattern hybrid
      wikictl mcp-config claude-code --pattern per-project
      wikictl mcp-config list
    """
    from wikictl.mcp_config import (
        build_snippet,
        list_clients,
        list_patterns,
    )

    if client == "list":
        table = Table(title="Supported MCP clients")
        table.add_column("Name", style="bold cyan")
        table.add_column("Title")
        table.add_column("Config location")
        for name, info in sorted(list_clients().items()):
            table.add_row(name, info["title"], info["config_hint"])
        console.print(table)
        console.print(f"\nPatterns: {', '.join(list_patterns())}")
        return

    # Resolve vault path even for per-project (we still need a hint).
    vault: Path
    if wiki_dir is not None:
        vault = wiki_dir.resolve()
    else:
        try:
            vault = _resolve_wiki(None).wiki_dir
        except typer.Exit:
            # No vault found — fall back to a placeholder.
            vault = Path("/path/to/your/vault")

    try:
        snippet = build_snippet(client, pattern, vault)
    except KeyError as e:
        err.print(f"[red]{e}[/red]")
        raise typer.Exit(code=1)

    info = list_clients()[client]
    console.print(f"[bold]{info['title']}[/bold] — {pattern} pattern")
    console.print(f"[dim]{info['config_hint']}[/dim]\n")
    console.print(snippet)


# ---------------------------------------------------------------------------
# serve-mcp
# ---------------------------------------------------------------------------
@app.command(name="serve-mcp")
def serve_mcp(
    wiki_dir: Optional[Path] = typer.Option(
        None, "--wiki-dir", "-d",
        help="Wiki root. If omitted, the server requires clients to pass "
             "a path or it walks up from cwd.",
    ),
    tool_prefix: str = typer.Option(
        "", "--tool-prefix",
        help="Prefix for all MCP tool names (e.g. 'project_'). Use this to "
             "run multiple wikictl MCP servers in the same client without "
             "tool-name collisions — for the hybrid vault pattern.",
    ),
) -> None:
    """Run the wikictl MCP server over stdio.

    \b
    Hybrid pattern (two MCP servers, distinct tool namespaces):
      Server 1 (central brain): no --tool-prefix
        → exposes wiki_search, wiki_capture, …
      Server 2 (project wiki):  --tool-prefix project_
        → exposes project_wiki_search, project_wiki_capture, …
    """
    from wikictl.mcp_server import run_stdio
    run_stdio(wiki_dir, tool_prefix=tool_prefix)


if __name__ == "__main__":
    app()
