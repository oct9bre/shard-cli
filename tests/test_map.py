from shard.core.graph import Engine, SlideGraph
from shard.core.models import Direction as D
from shard.core.models import Slide
from shard.tui.map import layout_map, render_map, visible_rooms


def make_world() -> SlideGraph:
    nodes = {
        "origin": Slide("origin", "", {D.DOWN: "corridor", D.RIGHT: "garden"}),
        "corridor": Slide("corridor", "", {D.UP: "origin", D.RIGHT: "workshop"}),
        "workshop": Slide("workshop", "", {D.LEFT: "corridor", D.UP: "pond"}),
        "garden": Slide("garden", "", {D.LEFT: "origin", D.DOWN: "pond"}),
        "pond": Slide("pond", "", {D.UP: "garden", D.RIGHT: "workshop"}),
    }
    return SlideGraph(nodes=nodes, start_node_id="origin")


def test_layout_follows_exits_and_uses_each_cell_once():
    pos = layout_map(make_world())

    assert pos["origin"] == (0, 0)
    assert pos["corridor"] == (0, 1)
    assert pos["workshop"] == (1, 1)
    assert pos["garden"] == (1, 0)
    assert len(set(pos.values())) == len(pos)
    assert set(pos) == set(make_world().nodes)


def test_layout_conflict_still_places_room_next_to_a_link():
    graph = make_world()
    pos = layout_map(graph)
    pond = pos["pond"]
    linked = {pos["garden"], pos["workshop"]}

    assert pond not in {pos["garden"], pos["workshop"]}
    assert min(
        abs(pond[0] - other[0]) + abs(pond[1] - other[1]) for other in linked
    ) == 1


def test_visible_rooms_hide_undiscovered_rooms():
    engine = Engine(make_world())

    assert visible_rooms(engine) == {"origin", "corridor", "garden"}

    engine.navigate(D.DOWN)
    assert visible_rooms(engine) == {"origin", "corridor", "garden", "workshop"}
    assert "pond" not in visible_rooms(engine)


def test_render_map_marks_current_visited_and_frontier():
    engine = Engine(make_world())
    positions = layout_map(engine.graph)

    first = render_map(engine, positions).plain
    assert "◆ origin" in first
    assert "○ corridor" in first
    assert "○ garden" in first
    assert "workshop" not in first
    assert "pond" not in first

    engine.navigate(D.DOWN)
    second = render_map(engine, positions).plain
    assert "● origin" in second
    assert "◆ corridor" in second
    assert "○ workshop" in second
    assert "pond" not in second
