import os
from pathlib import Path

from typer.testing import CliRunner

import shard.cli as shard_cli
from shard import __version__
from shard.cli import app

runner = CliRunner()
DEMO = Path(__file__).resolve().parents[1] / "examples" / "demo"


def _write_world(root: Path) -> None:
    (root / "origin.md").write_text(
        "---\nid: origin\ndown: next\n---\n\n# Origin\n", encoding="utf-8"
    )
    (root / "next.md").write_text(
        "---\nid: next\nup: origin\n---\n\n# Next\n", encoding="utf-8"
    )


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


def test_check_keeps_warning_rows_off_stdout(tmp_path: Path):
    _write_world(tmp_path)
    (tmp_path / "orphan.md").write_text(
        "---\nid: orphan\n---\n\n# Orphan\n", encoding="utf-8"
    )

    result = runner.invoke(app, ["check", str(tmp_path)])

    assert result.exit_code == 0
    assert "unreachable" not in result.stdout
    assert "orphan-file" not in result.stdout
    assert "OK" in result.stdout
    assert "unreachable" in result.stderr
    assert "orphan-file" in result.stderr


def test_check_reports_errors_on_stderr(tmp_path: Path):
    (tmp_path / "origin.md").write_text(
        "---\nid: origin\ndown: ghost\n---\n\n# Origin\n", encoding="utf-8"
    )

    result = runner.invoke(app, ["check", str(tmp_path)])

    assert result.exit_code == 1
    assert "dangling-exit" not in result.stdout
    assert "dangling-exit" in result.stderr
    assert "Invalid world" in result.stderr


def test_new_creates_a_valid_world(tmp_path: Path):
    world = tmp_path / "my-story"

    created = runner.invoke(app, ["new", str(world)])
    checked = runner.invoke(app, ["check", str(world)])

    assert created.exit_code == 0
    assert (world / "origin.md").exists()
    assert (world / "next.md").exists()
    assert checked.exit_code == 0


def test_new_refuses_non_empty_directory_without_force(tmp_path: Path):
    (tmp_path / "keep.txt").write_text("keep", encoding="utf-8")

    result = runner.invoke(app, ["new", str(tmp_path)])

    assert result.exit_code == 1
    assert "Use --force to write anyway." in " ".join(result.stderr.split())
    assert sorted(p.name for p in tmp_path.iterdir()) == ["keep.txt"]


def test_new_rolls_back_when_replace_fails(tmp_path: Path, monkeypatch):
    _write_world(tmp_path)
    (tmp_path / "keep.txt").write_text("keep", encoding="utf-8")
    original = {p.name: p.read_bytes() for p in tmp_path.iterdir()}

    real_replace = os.replace
    calls = {"count": 0}

    def flaky_replace(src, dst):
        calls["count"] += 1
        if calls["count"] == 2:
            raise OSError("simulated disk failure")
        return real_replace(src, dst)

    monkeypatch.setattr(shard_cli.os, "replace", flaky_replace)

    result = runner.invoke(app, ["new", "--force", str(tmp_path)])

    assert result.exit_code == 1
    assert "could not write starter slides" in result.stderr
    assert {p.name: p.read_bytes() for p in tmp_path.iterdir()} == original


def test_run_refuses_non_interactive_terminal():
    result = runner.invoke(app, ["run", str(DEMO)])

    assert result.exit_code == 1
    assert "interactive terminal" in result.output
