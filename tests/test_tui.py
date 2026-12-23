import asyncio

import pytest
from rich.console import Console
from rich.text import Text

from shard.core.graph import Engine, SlideGraph
from shard.core.models import Direction as D
from shard.core.models import Slide
from shard.tui.app import MapScreen, ShardApp
from shard.tui.soul import SOUL_AVAILABLE


def make_engine() -> Engine:
    graph = SlideGraph(
        nodes={
            "origin": Slide(
                "origin",
                "# Start\n\nGo down.\n\n::: fade duration=5\nSlow opening.\n:::\n",
                {D.DOWN: "next"},
            ),
            "next": Slide(
                "next",
                "# Next\n\nBack up.\n\n::: fade duration=5\nSlow arrival.\n:::\n",
                {D.UP: "origin"},
            ),
        },
        start_node_id="origin",
    )
    return Engine(graph)


def test_tab_toggles_map_and_blocks_movement_behind_it():
    async def run():
        engine = make_engine()
        app = ShardApp(engine=engine, world_name="probe")
        async with app.run_test(size=(100, 30)) as pilot:
            await pilot.pause()

            await pilot.press("tab")
            await pilot.pause()
            assert isinstance(app.screen, MapScreen)

            await pilot.press("down")
            await pilot.pause()
            assert engine.active_id == "origin"

            await pilot.press("tab")
            await pilot.pause()
            assert not isinstance(app.screen, MapScreen)

            await pilot.press("down")
            await pilot.pause()
            assert engine.active_id == "next"

    asyncio.run(run())


@pytest.mark.skipif(not SOUL_AVAILABLE, reason="soul-cli is not installed")
def test_soul_plays_first_visit_and_space_skips():
    async def run():
        engine = make_engine()
        app = ShardApp(engine=engine, world_name="probe")
        async with app.run_test(size=(100, 30)) as pilot:
            await pilot.pause()
            assert app.use_soul
            assert app.playing

            await pilot.press("space")
            await pilot.pause()
            assert not app.playing
            assert "Go down." in app.query_one("#slide-body").render().plain

    asyncio.run(run())


@pytest.mark.skipif(not SOUL_AVAILABLE, reason="soul-cli is not installed")
def test_soul_revisiting_a_slide_is_instant():
    async def run():
        engine = make_engine()
        app = ShardApp(engine=engine, world_name="probe")
        async with app.run_test(size=(100, 30)) as pilot:
            await pilot.pause()
            await pilot.press("space")
            await pilot.pause()

            await pilot.press("down")
            await pilot.pause()
            assert engine.active_id == "next"
            assert app.playing
            await pilot.press("space")
            await pilot.pause()

            await pilot.press("b")
            await pilot.pause()
            assert engine.active_id == "origin"
            assert not app.playing
            assert "Go down." in app.query_one("#slide-body").render().plain

    asyncio.run(run())


def test_no_soul_option_keeps_the_markdown_body():
    async def run():
        engine = make_engine()
        app = ShardApp(engine=engine, world_name="probe", soul=False)
        async with app.run_test(size=(100, 30)) as pilot:
            await pilot.pause()
            assert not app.use_soul
            assert app.query_one("#slide-body").__class__.__name__ == "SlideBody"

    asyncio.run(run())


def test_strip_soul_directives_for_fallback():
    from shard.tui.soul import strip_directives

    raw = "::: fade duration=1.4\nThe path ends in white dust.\n:::\n\nAfter.\n"
    plain = strip_directives(raw)

    assert ":::" not in plain
    assert "The path ends in white dust." in plain
    assert "After." in plain


def test_strip_soul_directives_ignores_code_fences():
    from shard.tui.soul import strip_directives

    raw = "```text\n::: fade\n```\n"
    assert "::: fade" in strip_directives(raw)


def test_strip_soul_directives_removes_inline_tags():
    from shard.tui.soul import strip_directives

    raw = "Inline [fade:duration=1.4;from=grey50]prose[/fade] stays, `[fade]code[/fade]` too.\n"
    plain = strip_directives(raw)

    assert plain == "Inline prose stays, `[fade]code[/fade]` too.\n"


def test_soul_output_tolerates_unknown_inline_style():
    from shard.tui.soul import SHARD_SOUL_THEME, SoulOutput

    app = FakeHost()
    console = Console(
        width=40,
        force_terminal=False,
        color_system="truecolor",
        theme=SHARD_SOUL_THEME.rich_theme(),
        highlight=False,
    )
    output = SoulOutput(app, FakeStage(), console, 1)
    line = Text()
    line.append("prose", style="soul.fade")
    output.write_line(line)

    assert app.shown[-1].plain == "prose"


class FakeStage:
    pass


class FakeHost:
    def __init__(self) -> None:
        self.generation = 1
        self.shown: list[Text] = []

    def show_output(self, stage, screen, generation: int) -> None:
        if generation == self.generation:
            self.shown.append(screen)


def test_soul_stage_show_is_host_neutral():
    from textual.app import App, ComposeResult

    from shard.tui.soul import SoulStage

    class HostApp(App[None]):
        def __init__(self, with_follow: bool) -> None:
            super().__init__()
            self.with_follow = with_follow
            self.followed = 0

        def compose(self) -> ComposeResult:
            yield SoulStage(id="stage")

        def follow_output(self) -> None:
            self.followed += 1

    async def run():
        plain = HostApp(with_follow=False)
        async with plain.run_test() as pilot:
            await pilot.pause()
            stage = plain.query_one("#stage", SoulStage)
            stage.show(Text("hi"), follow=True)
            assert stage.render().plain == "hi"

        following = HostApp(with_follow=True)
        async with following.run_test() as pilot:
            await pilot.pause()
            stage = following.query_one("#stage", SoulStage)
            stage.show(Text("hi"), follow=True)
            assert following.followed == 1

    asyncio.run(run())


def test_map_scrolls_both_axes_without_moving_the_engine():
    from textual.containers import ScrollableContainer
    from textual.widgets import Static

    from shard.core.graph import Engine, SlideGraph
    from shard.core.models import Slide

    graph = SlideGraph(
        nodes={
            "hub": Slide(
                "hub",
                "[[up]] [[right]] [[down]] [[left]]",
                {D.UP: "up", D.RIGHT: "right", D.DOWN: "down", D.LEFT: "left"},
            ),
            "up": Slide("up", "north", {D.DOWN: "hub"}),
            "right": Slide("right", "east", {D.LEFT: "hub"}),
            "down": Slide("down", "south", {D.UP: "hub"}),
            "left": Slide("left", "west", {D.RIGHT: "hub"}),
        },
        start_node_id="hub",
    )
    engine = Engine(graph)

    async def run():
        app = ShardApp(engine=engine, world_name="probe", soul=False)
        async with app.run_test(size=(40, 14)) as pilot:
            await pilot.pause()
            await pilot.press("tab")
            await pilot.pause(0.2)
            scroller = app.screen.query_one("#map-scroll", ScrollableContainer)
            canvas = app.screen.query_one("#map-canvas", Static)
            assert scroller.max_scroll_x > 0
            assert scroller.max_scroll_y > 0
            assert max(len(line) for line in canvas.content.plain.splitlines()) == 54

            await pilot.press("right")
            await pilot.pause()
            assert scroller.scroll_x > 0
            await pilot.press("down")
            await pilot.pause()
            assert scroller.scroll_y > 0
            await pilot.press("left")
            await pilot.pause()
            assert scroller.scroll_x == 0
            await pilot.press("up")
            await pilot.pause()
            assert scroller.scroll_y == 0
            assert engine.active_id == "hub"

    asyncio.run(run())
