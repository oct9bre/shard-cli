from shard.core.graph import Engine, SlideGraph, format_tree, validate_graph
from shard.core.models import Direction, Severity, Slide


def make_graph(**kwargs) -> SlideGraph:
    nodes = {
        "origin": Slide("origin", "start", {Direction.DOWN: "memory"}),
        "memory": Slide("memory", "memory", {Direction.UP: "origin"}),
    }
    nodes.update(kwargs.pop("nodes", {}))
    return SlideGraph(nodes=nodes, **kwargs)


def codes(issues):
    return {issue.code for issue in issues}


def test_valid_graph_has_no_errors():
    issues = validate_graph(make_graph())
    assert [issue for issue in issues if issue.severity == Severity.ERROR] == []


def test_dangling_exit_is_an_error():
    graph = make_graph(
        nodes={
            "origin": Slide("origin", "start", {Direction.DOWN: "ghost"}),
        }
    )
    issues = validate_graph(graph)
    assert any(issue.code == "dangling-exit" and issue.severity == Severity.ERROR for issue in issues)


def test_missing_start_is_an_error():
    graph = SlideGraph(
        nodes={"origin": Slide("origin", "start")},
        start_node_id="nope",
    )
    issues = validate_graph(graph)
    assert any(issue.code == "missing-start" and issue.severity == Severity.ERROR for issue in issues)


def test_unreachable_slide_is_a_warning():
    graph = make_graph(
        nodes={"island": Slide("island", "alone")},
    )
    issues = validate_graph(graph)
    assert any(issue.code == "unreachable" and issue.severity == Severity.WARNING for issue in issues)


def test_orphan_slide_is_a_warning_but_the_start_is_not():
    graph = make_graph(nodes={"island": Slide("island", "alone")})
    issues = validate_graph(graph)

    orphans = [issue for issue in issues if issue.code == "orphan-file"]
    assert [issue.source for issue in orphans] == ["island"]
    assert orphans[0].severity == Severity.WARNING
    assert "not referenced by any exit" in orphans[0].message


def test_orphan_check_uses_full_graph_in_degree():
    # q is an orphan root; p is only referenced by q, so it is unreachable
    # but not in-degree zero. x and y form a disconnected cycle: neither has
    # in-degree zero, and both are still reported as unreachable.
    graph = make_graph(
        nodes={
            "q": Slide("q", "", {Direction.DOWN: "p"}),
            "p": Slide("p", ""),
            "x": Slide("x", "", {Direction.RIGHT: "y"}),
            "y": Slide("y", "", {Direction.LEFT: "x"}),
        }
    )
    issues = validate_graph(graph)

    orphans = sorted(issue.source for issue in issues if issue.code == "orphan-file")
    unreachable = sorted(
        issue.source for issue in issues if issue.code == "unreachable"
    )
    assert orphans == ["q"]
    assert unreachable == ["p", "q", "x", "y"]


def test_dead_end_is_an_info():
    graph = SlideGraph(nodes={"origin": Slide("origin", "start")})
    issues = validate_graph(graph)
    assert any(issue.code == "dead-end" and issue.severity == Severity.INFO for issue in issues)


def test_self_loop_is_a_warning():
    graph = SlideGraph(
        nodes={"origin": Slide("origin", "start", {Direction.DOWN: "origin"})}
    )
    issues = validate_graph(graph)
    assert any(issue.code == "self-loop" and issue.severity == Severity.WARNING for issue in issues)


def test_empty_graph_is_an_error():
    issues = validate_graph(SlideGraph(nodes={}, start_node_id="origin"))
    assert "no-slides" in codes(issues)


def test_engine_tracks_visited_and_restarts():
    engine = Engine(make_graph())

    assert engine.active_id == "origin"
    assert engine.is_visited("origin")
    assert not engine.is_visited("memory")
    assert engine.previous_id is None

    assert engine.navigate(Direction.DOWN)
    assert engine.active_id == "memory"
    assert engine.is_visited("memory")
    assert engine.previous_id == "origin"

    assert engine.back()
    assert engine.active_id == "origin"

    engine.navigate(Direction.DOWN)
    engine.restart()

    assert engine.active_id == "origin"
    assert engine.history == []
    assert engine.visited == {"origin"}


def test_format_tree_marks_cycles_and_unreachable():
    graph = make_graph(nodes={"island": Slide("island", "alone")})
    tree = format_tree(graph)

    assert "origin  (start)" in tree
    assert "down → memory" in tree
    assert "(cycle)" in tree
    assert "unreachable: island" in tree


def test_format_tree_marks_shared_nodes_as_seen():
    nodes = {
        "origin": Slide("origin", "", {Direction.DOWN: "a", Direction.RIGHT: "b"}),
        "a": Slide("a", "", {Direction.DOWN: "c"}),
        "b": Slide("b", "", {Direction.DOWN: "c"}),
        "c": Slide("c", ""),
    }
    tree = format_tree(SlideGraph(nodes=nodes, start_node_id="origin"))

    assert tree.count("→ c") == 2
    assert "(seen)" in tree


