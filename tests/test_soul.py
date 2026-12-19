from pathlib import Path

import pytest
from rich.console import Console
from rich.text import Text

from shard.core.parser import load_world
from shard.tui.soul import (
    PLAYBACK_SPEED,
    SHARD_SOUL_THEME,
    SOUL_AVAILABLE,
    SoulOutput,
    play_document,
    shard_layout,
)

pytestmark = pytest.mark.skipif(not SOUL_AVAILABLE, reason="soul-cli is not installed")


def make_console(width: int = 76) -> Console:
    return Console(
        width=width,
        force_terminal=False,
        color_system="truecolor",
        theme=SHARD_SOUL_THEME.rich_theme(),
        highlight=False,
    )


class NoopClock:
    def now(self) -> float:
        return 0.0

    def sleep(self, seconds: float) -> None:
        return None


class FakeApp:
    def __init__(self, generation: int = 1) -> None:
        self.generation = generation
        self.playing = False
        self.shown: list[Text] = []

    def show_output(self, stage, screen: Text, generation: int) -> None:
        if generation == self.generation:
            self.shown.append(screen)


class FakeStage:
    pass


def test_shard_layout_wraps_inside_the_reading_column():
    from soul.document import Block

    console = make_console(76)
    text = Text(
        "Look at the arrows below the text. Three of them lead somewhere. "
        "One is only the outline of a direction."
    )
    lines = shard_layout(Block(kind="paragraph", text=text), console, 76, last=True)

    assert all(len(line.plain) <= 76 for line in lines)
    assert "the outline of a direction." in " ".join(line.plain for line in lines)


def test_soul_output_commits_and_rewrites_lines():
    # The output protocol is terminal-shaped: write_text appends, rewrite_line
    # replaces the current line, newline commits it.
    app = FakeApp()
    output = SoulOutput(app, FakeStage(), make_console(30), 1)
    output.write_text(Text("Hel"))
    output.write_text(Text("lo"))
    output.newline()
    output.rewrite_line(Text("World"))
    output.newline()

    assert app.shown[-1].plain == "Hello\nWorld"


def test_soul_output_ignores_stale_generations():
    app = FakeApp(generation=2)
    output = SoulOutput(app, FakeStage(), make_console(30), 1)
    output.write_line(Text("late frame"))

    assert app.shown == []


def test_play_document_runs_directives_and_default_typewriter():
    from soul.effects.base import RenderContext
    from soul.output import Capabilities
    from soul.parse import parse_markdown

    class Recorder:
        def __init__(self) -> None:
            self.console = make_console(60)
            self.width = 60
            self.capabilities = Capabilities(
                width=60, is_tty=True, color=True, truecolor=True, instant=False
            )
            self.lines: list[str] = []
            self.rewrites = 0
            self.writes = 0
            self.rewritten: list[str] = []

        def write_line(self, text: Text) -> None:
            self.lines.append(text.plain)

        def write_text(self, text: Text) -> None:
            self.writes += 1

        def rewrite_line(self, text: Text, *, erase: bool = True) -> None:
            self.rewrites += 1
            self.rewritten.append(text.plain)

        def hide_cursor(self) -> None:
            return None

        def show_cursor(self) -> None:
            return None

        def newline(self) -> None:
            return None

        def reset(self) -> None:
            return None

    document = parse_markdown("::: fade duration=0.6\nHello **world**.\n:::\n\nPlain text.\n")
    output = Recorder()
    context = RenderContext(
        output=output,
        theme=SHARD_SOUL_THEME,
        clock=NoopClock(),
        instant=False,
        speed=PLAYBACK_SPEED,
        fps=30,
    )

    play_document(document, context)

    assert "Hello world." in output.rewritten  # fade settled on the full line
    assert output.rewrites > 0  # fade drew frames
    assert output.writes > 0  # default typewriter wrote characters


def test_demo_world_has_valid_soul_directives():
    from soul.parse import parse_markdown

    world = Path(__file__).resolve().parents[1] / "examples" / "demo"
    result = load_world(world)
    assert result.ok

    directive_names = set()
    for slide in result.slides.values():
        document = parse_markdown(slide.content)
        assert document.warnings == ()
        for block in document.blocks:
            directive_names.update(directive.name for directive in block.directives)

    assert {"echo", "reveal", "sweep", "fade"} <= directive_names
