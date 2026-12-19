import asyncio

import pytest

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
