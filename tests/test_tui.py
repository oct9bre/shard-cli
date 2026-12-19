import asyncio

from shard.core.graph import Engine, SlideGraph
from shard.core.models import Direction as D
from shard.core.models import Slide
from shard.tui.app import MapScreen, ShardApp


def make_engine() -> Engine:
    graph = SlideGraph(
        nodes={
            "origin": Slide("origin", "# Start\n\nGo down.", {D.DOWN: "next"}),
            "next": Slide("next", "# Next\n\nBack up.", {D.UP: "origin"}),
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
