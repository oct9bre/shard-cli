from pathlib import Path
import typer

from .core.graph import Engine, SlideGraph
from .core.parser import load_slides_from_directory
from .tui.app import ShardApp

app = typer.Typer(name="shard", help="Shard — Non-Linear Document Engine")


@app.command()
def hi(user: str = "World"):
    print(f"Hello {user}!")


@app.command()
def run(
    path: Path = typer.Argument(
        Path("."),
        help="Path to directory containing slide shards",
    ),
    start: str = typer.Option("origin", "--start", "-s", help="ID of starting slide node"),
):
    """Explore a directory of shards interactively."""
    if not path.exists() or not path.is_dir():
        typer.echo(f"Error: Path '{path}' is not a valid directory.")
        raise typer.Exit(code=1)

    slides = load_slides_from_directory(path)

    if not slides:
        typer.echo(f"No .md shards found in: {path}")
        raise typer.Exit(code=1)

    graph = SlideGraph(nodes=slides, start_node_id=start)
    engine = Engine(graph=graph)

    tui_app = ShardApp(engine=engine)
    tui_app.run()


if __name__ == "__main__":
    app()
