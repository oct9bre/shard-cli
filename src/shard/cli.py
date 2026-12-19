import sys
from pathlib import Path
from typing import List, Optional, Tuple

import typer
from rich.console import Console
from rich.table import Table

from . import __version__
from .core.graph import Engine, SlideGraph, format_tree, validate_graph
from .core.models import Issue, Severity
from .core.parser import load_world

app = typer.Typer(
    name="shard",
    help="Shard — a terminal engine for non-linear, explorable documents",
)
console = Console()
err_console = Console(stderr=True)


def _version_callback(value: bool) -> None:
    if value:
        typer.echo(f"shard {__version__}")
        raise typer.Exit()


@app.callback()
def main(
    version: bool = typer.Option(
        None,
        "--version",
        callback=_version_callback,
        is_eager=True,
        help="Show the version and exit.",
    ),
) -> None:
    """Explore non-linear Markdown worlds in the terminal."""

SEVERITY_ORDER = {Severity.ERROR: 0, Severity.WARNING: 1, Severity.INFO: 2}
SEVERITY_STYLE = {
    Severity.ERROR: "bold red",
    Severity.WARNING: "yellow",
    Severity.INFO: "dim",
}
SEVERITY_SYMBOL = {Severity.ERROR: "x", Severity.WARNING: "!", Severity.INFO: "."}

ORIGIN_TEMPLATE = """\
---
id: origin
down: next
# Exits are slide ids. Uncomment and edit to branch:
# up: future
# left: past
# right: another_branch
---

# Origin

This is where the reader starts.

Replace this text with whatever you want to write.

The `down` exit above points to `next.md`. Open that file and keep going.
"""

NEXT_TEMPLATE = """\
---
id: next
up: origin
# down: another_slide
---

# Next

A second place, linked back to the first.

Each Markdown file is a slide. Each slide can have up to four exits: `up`,
`down`, `left` and `right`.
"""


def _analyze(path: Path, start: Optional[str]) -> Tuple[Optional[SlideGraph], List[Issue]]:
    """Load a world and validate its graph. Returns (graph, issues)."""
    result = load_world(path)
    issues = list(result.issues)

    if not result.slides:
        return None, issues

    chosen = start
    if chosen is None:
        if "origin" in result.slides:
            chosen = "origin"
        else:
            chosen = next(iter(result.slides))
            issues.append(
                Issue(
                    Severity.WARNING,
                    "no-origin",
                    f"no 'origin' slide; starting at '{chosen}' (use --start to choose)",
                )
            )

    graph = SlideGraph(nodes=result.slides, start_node_id=chosen)
    issues.extend(validate_graph(graph))
    return graph, issues


def _print_issues(issues: List[Issue], out: Console = console) -> None:
    if not issues:
        return

    ordered = sorted(
        issues,
        key=lambda issue: (
            SEVERITY_ORDER[issue.severity],
            issue.source or "",
            issue.code,
        ),
    )

    table = Table(show_header=True, header_style="bold", box=None, pad_edge=False)
    table.add_column("", width=1)
    table.add_column("severity", width=8)
    table.add_column("code", width=15)
    table.add_column("message")
    table.add_column("source", style="dim")

    for issue in ordered:
        style = SEVERITY_STYLE[issue.severity]
        table.add_row(
            f"[{style}]{SEVERITY_SYMBOL[issue.severity]}[/]",
            f"[{style}]{issue.severity.value}[/]",
            issue.code,
            issue.message,
            issue.source or "",
        )

    out.print(table)


def _split_issues(issues: List[Issue]) -> Tuple[List[Issue], List[Issue], List[Issue]]:
    errors = [issue for issue in issues if issue.severity == Severity.ERROR]
    warnings = [issue for issue in issues if issue.severity == Severity.WARNING]
    infos = [issue for issue in issues if issue.severity == Severity.INFO]
    return errors, warnings, infos


@app.command()
def check(
    path: Path = typer.Argument(
        Path("."),
        help="Path to the directory containing the shard world",
    ),
    start: Optional[str] = typer.Option(
        None,
        "--start",
        "-s",
        help="ID of the starting slide (defaults to 'origin')",
    ),
):
    """Validate a world: slide IDs, exits, start node, and reachability."""
    if not path.exists() or not path.is_dir():
        err_console.print(f"[bold red]Error:[/] '{path}' is not a valid directory.")
        raise typer.Exit(code=1)

    graph, issues = _analyze(path, start)
    errors, warnings, infos = _split_issues(issues)

    _print_issues(issues)

    if graph is None or errors:
        err_console.print(
            f"\n[bold red]Invalid world:[/] "
            f"{len(errors)} error(s), {len(warnings)} warning(s)."
        )
        raise typer.Exit(code=1)

    exit_count = sum(len(slide.exits) for slide in graph.nodes.values())
    info = f"{len(graph.nodes)} slide(s), {exit_count} exit(s)"
    info += f", start '{graph.start_node_id}'"
    if warnings:
        info += f", {len(warnings)} warning(s)"
    if infos:
        info += f", {len(infos)} note(s)"

    console.print(f"\n[bold green]OK[/] — {info}.")


@app.command()
def graph(
    path: Path = typer.Argument(
        Path("."),
        help="Path to the directory containing the shard world",
    ),
    start: Optional[str] = typer.Option(
        None,
        "--start",
        "-s",
        help="ID of the starting slide (defaults to 'origin')",
    ),
):
    """Print the world's navigation graph from the starting slide."""
    if not path.exists() or not path.is_dir():
        err_console.print(f"[bold red]Error:[/] '{path}' is not a valid directory.")
        raise typer.Exit(code=1)

    world, issues = _analyze(path, start)
    errors, warnings, _ = _split_issues(issues)

    if world is None or errors:
        _print_issues(errors, err_console)
        err_console.print(
            f"\n[bold red]Cannot draw the graph:[/] {len(errors)} error(s)."
        )
        raise typer.Exit(code=1)

    console.print(format_tree(world), markup=False, highlight=False)

    if warnings:
        err_console.print(
            f"\n[dim]{len(warnings)} warning(s) — "
            f"run 'shard check {path}' for details.[/]"
        )


@app.command()
def new(
    path: Path = typer.Argument(
        ...,
        help="Directory to create the world in",
    ),
    force: bool = typer.Option(
        False,
        "--force",
        "-f",
        help="Write into a non-empty directory",
    ),
):
    """Create a starter world with two linked slides."""
    if path.exists():
        if not path.is_dir():
            err_console.print(
                f"[bold red]Error:[/] '{path}' exists and is not a directory."
            )
            raise typer.Exit(code=1)
        if any(path.iterdir()) and not force:
            err_console.print(
                f"[bold red]Error:[/] '{path}' is not empty. "
                "Use --force to write anyway."
            )
            raise typer.Exit(code=1)

    try:
        path.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        err_console.print(f"[bold red]Error:[/] could not create '{path}': {exc}")
        raise typer.Exit(code=1) from exc

    for name, content in (("origin.md", ORIGIN_TEMPLATE), ("next.md", NEXT_TEMPLATE)):
        target = path / name
        target.write_text(content, encoding="utf-8")
        console.print(f"[green]created[/] {target}")

    console.print(
        f"\nNext steps:\n"
        f"  shard run {path}\n"
        f"  shard graph {path}\n"
        f"  shard check {path}"
    )


@app.command()
def run(
    path: Path = typer.Argument(
        Path("."),
        help="Path to directory containing slide shards",
    ),
    start: Optional[str] = typer.Option(
        None,
        "--start",
        "-s",
        help="ID of starting slide node (defaults to 'origin')",
    ),
    soul: bool = typer.Option(
        True,
        "--soul/--no-soul",
        help="Animate slides with Soul when it is available",
    ),
):
    """Explore a directory of shards interactively."""
    if not path.exists() or not path.is_dir():
        typer.echo(f"Error: Path '{path}' is not a valid directory.", err=True)
        raise typer.Exit(code=1)

    graph, issues = _analyze(path, start)
    errors, warnings, _ = _split_issues(issues)

    if graph is None or errors:
        _print_issues(errors, err_console)
        typer.echo(
            f"\nCannot start: {len(errors)} error(s) found. Run 'shard check {path}' for details.",
            err=True,
        )
        raise typer.Exit(code=1)

    if warnings:
        typer.echo(
            f"Warning: {len(warnings)} issue(s) found. Run 'shard check {path}' for details.",
            err=True,
        )

    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        typer.echo("Error: 'shard run' requires an interactive terminal.", err=True)
        raise typer.Exit(code=1)

    # Imported lazily so `check` works without the TUI dependencies installed.
    from .tui.app import ShardApp

    engine = Engine(graph=graph)
    tui_app = ShardApp(
        engine=engine,
        world_name=path.resolve().name,
        soul=soul,
    )
    tui_app.run()


if __name__ == "__main__":
    app()
