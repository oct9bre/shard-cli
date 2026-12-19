from pathlib import Path

from typer.testing import CliRunner

from shard import __version__
from shard.cli import app

runner = CliRunner()
DEMO = Path(__file__).resolve().parents[1] / "examples" / "demo"


def test_version_flag():
    result = runner.invoke(app, ["--version"])

    assert result.exit_code == 0
    assert result.stdout.strip() == f"shard {__version__}"


def test_help_lists_public_commands():
    result = runner.invoke(app, ["--help"])

    assert result.exit_code == 0
    for command in ("check", "graph", "new", "run"):
        assert command in result.stdout
    assert "│ hi " not in result.stdout


def test_check_accepts_demo_world():
    result = runner.invoke(app, ["check", str(DEMO)])

    assert result.exit_code == 0
    assert "OK" in result.stdout


def test_new_creates_a_valid_world(tmp_path: Path):
    world = tmp_path / "my-story"

    created = runner.invoke(app, ["new", str(world)])
    checked = runner.invoke(app, ["check", str(world)])

    assert created.exit_code == 0
    assert (world / "origin.md").exists()
    assert (world / "next.md").exists()
    assert checked.exit_code == 0


def test_run_refuses_non_interactive_terminal():
    result = runner.invoke(app, ["run", str(DEMO)])

    assert result.exit_code == 1
    assert "interactive terminal" in result.output
