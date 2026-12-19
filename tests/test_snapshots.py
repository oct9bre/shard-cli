from pathlib import Path

from typer.testing import CliRunner

from shard.cli import app

MALFORMED = Path(__file__).parent / "fixtures" / "malformed"


def test_check_malformed_world_snapshot(snapshot):
    result = CliRunner().invoke(app, ["check", str(MALFORMED)])

    assert result.exit_code == 1
    assert result.stdout == ""
    # Rich pads table rows to the console width; trailing blanks are not meaningful.
    assert [line.rstrip() for line in result.stderr.splitlines()] == snapshot
