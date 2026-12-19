import os
import sys
import tempfile
from pathlib import Path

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


def _restore_file(target: Path, original: bytes) -> None:
    fd, tmp_name = tempfile.mkstemp(
        prefix=f".{target.name}.", suffix=".restore", dir=target.parent
    )
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(original)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path, target)
    finally:
        tmp_path.unlink(missing_ok=True)


def _write_files_atomically(
    directory: Path, files: tuple[tuple[str, str], ...]
) -> None:
    """Stage every file, then replace targets; restore prior files on error."""
    staged: list[tuple[Path, Path]] = []
    originals: dict[Path, bytes | None] = {}
    try:
        for name, content in files:
            target = directory / name
            originals[target] = target.read_bytes() if target.exists() else None
            fd, tmp_name = tempfile.mkstemp(
                prefix=f".{name}.", suffix=".tmp", dir=directory
            )
            tmp_path = Path(tmp_name)
            try:
                with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
                    handle.write(content)
                    handle.flush()
                    os.fsync(handle.fileno())
            except BaseException:
                tmp_path.unlink(missing_ok=True)
                raise
            staged.append((tmp_path, target))

        replaced: list[Path] = []
        try:
            for tmp_path, target in staged:
                os.replace(tmp_path, target)
                replaced.append(target)
        except OSError:
            for target in reversed(replaced):
                original = originals[target]
                try:
                    if original is None:
                        target.unlink(missing_ok=True)
                    else:
                        _restore_file(target, original)
                except OSError:
                    pass
            raise
    finally:
        for tmp_path, _ in staged:
            tmp_path.unlink(missing_ok=True)


def _analyze(path: Path, start: str | None) -> tuple[SlideGraph | None, list[Issue]]:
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


def _print_issues(issues: list[Issue], out: Console = console) -> None:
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


def _split_issues(issues: list[Issue]) -> tuple[list[Issue], list[Issue], list[Issue]]:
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
    start: str | None = typer.Option(
        None,
        "--start",
        "-s",
        help="ID of the starting slide (defaults to 'origin')",
    ),
) -> None:
    """Validate a world: slide IDs, exits, start node, reachability, orphans."""
    if not path.exists() or not path.is_dir():
        err_console.print(f"[bold red]Error:[/] '{path}' is not a valid directory.")
        raise typer.Exit(code=1)

    graph, issues = _analyze(path, start)
    errors, warnings, infos = _split_issues(issues)

    _print_issues(issues, err_console)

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
    start: str | None = typer.Option(
        None,
        "--start",
        "-s",
        help="ID of the starting slide (defaults to 'origin')",
    ),
) -> None:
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
) -> None:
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

    try:
        _write_files_atomically(
            path,
            (("origin.md", ORIGIN_TEMPLATE), ("next.md", NEXT_TEMPLATE)),
        )
    except OSError as exc:
        err_console.print(
            f"[bold red]Error:[/] could not write starter slides in '{path}': {exc}"
        )
        raise typer.Exit(code=1) from exc

    for name in ("origin.md", "next.md"):
        console.print(f"[green]created[/] {path / name}")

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
    start: str | None = typer.Option(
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
) -> None:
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
