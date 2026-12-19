from collections import deque
from dataclasses import dataclass, field

from .models import Direction, Issue, Severity, Slide

DIRECTION_ORDER = (Direction.UP, Direction.DOWN, Direction.LEFT, Direction.RIGHT)


@dataclass
class SlideGraph:
    nodes: dict[str, Slide] = field(default_factory=dict)
    start_node_id: str | None = None

    def __post_init__(self) -> None:
        if self.nodes and not self.start_node_id:
            # Fallback to 'origin' if present, otherwise pick the first loaded node
            self.start_node_id = "origin" if "origin" in self.nodes else next(iter(self.nodes))

    def get_slide(self, slide_id: str) -> Slide | None:
        return self.nodes.get(slide_id)


class Engine:
    def __init__(self, graph: SlideGraph) -> None:
        start = graph.start_node_id
        if not start or start not in graph.nodes:
            raise ValueError("Graph must contain a valid starting slide ID.")

        self.graph: SlideGraph = graph
        self.active_id: str = start
        self.history: list[str] = []
        self.visited: set[str] = {start}

    @property
    def current_slide(self) -> Slide:
        return self.graph.nodes[self.active_id]

    @property
    def previous_id(self) -> str | None:
        """The slide the reader came from, if any."""
        return self.history[-1] if self.history else None

    def is_visited(self, slide_id: str) -> bool:
        return slide_id in self.visited

    def navigate(self, direction: Direction) -> bool:
        """Attempts to move in the given direction. Returns True if successful."""
        target_id = self.current_slide.get_exit(direction)
        if target_id and target_id in self.graph.nodes:
            self.history.append(self.active_id)
            self.active_id = target_id
            self.visited.add(target_id)
            return True
        return False

    def back(self) -> bool:
        """Returns to the previously visited slide if history exists."""
        if self.history:
            self.active_id = self.history.pop()
            return True
        return False

    def restart(self) -> None:
        """Return to the starting slide and clear the trail."""
        start = self.graph.start_node_id
        if start is None:
            raise ValueError("Graph has no starting slide ID.")
        self.active_id = start
        self.history.clear()
        self.visited = {start}


def validate_graph(graph: SlideGraph) -> list[Issue]:
    """Check the loaded graph for broken links and unreachable slides."""
    issues: list[Issue] = []

    if not graph.nodes:
        issues.append(Issue(Severity.ERROR, "no-slides", "the document has no slides"))
        return issues

    start = graph.start_node_id
    if not start:
        issues.append(
            Issue(
                Severity.ERROR,
                "no-start",
                "no starting slide is defined (expected 'origin' or --start)",
            )
        )
        return issues

    if start not in graph.nodes:
        available = ", ".join(sorted(graph.nodes)[:8])
        issues.append(
            Issue(
                Severity.ERROR,
                "missing-start",
                f"starting slide '{start}' does not exist (available: {available})",
            )
        )
        return issues

    for slide in sorted(graph.nodes.values(), key=lambda slide: slide.id):
        if not slide.exits:
            issues.append(
                Issue(
                    Severity.INFO,
                    "dead-end",
                    f"'{slide.id}' has no exits (dead end)",
                    slide.id,
                )
            )

        for direction, target in slide.exits.items():
            if target == slide.id:
                issues.append(
                    Issue(
                        Severity.WARNING,
                        "self-loop",
                        f"'{slide.id}' has a {direction.value} exit to itself",
                        slide.id,
                    )
                )
            elif target not in graph.nodes:
                issues.append(
                    Issue(
                        Severity.ERROR,
                        "dangling-exit",
                        f"'{slide.id}' has a {direction.value} exit to unknown slide '{target}'",
                        slide.id,
                    )
                )

    incoming = {slide_id: 0 for slide_id in graph.nodes}
    for slide in graph.nodes.values():
        for target in slide.exits.values():
            if target in incoming:
                incoming[target] += 1

    for slide_id in sorted(incoming):
        if slide_id != start and incoming[slide_id] == 0:
            issues.append(
                Issue(
                    Severity.WARNING,
                    "orphan-file",
                    f"'{slide_id}' is not referenced by any exit (orphan file)",
                    slide_id,
                )
            )

    visited = {start}
    queue = deque([start])
    while queue:
        current = graph.nodes[queue.popleft()]
        for target in current.exits.values():
            if target in graph.nodes and target not in visited:
                visited.add(target)
                queue.append(target)

    for slide_id in sorted(set(graph.nodes) - visited):
        issues.append(
            Issue(
                Severity.WARNING,
                "unreachable",
                f"'{slide_id}' cannot be reached from '{start}'",
                slide_id,
            )
        )

    return issues


def format_tree(graph: SlideGraph) -> str:
    """Render the world as an ASCII tree from the starting slide."""
    start = graph.start_node_id
    if not start or start not in graph.nodes:
        return ""

    lines = [f"{start}  (start)"]
    expanded = {start}

    def walk(node_id: str, prefix: str, path: set[str]) -> None:
        slide = graph.nodes[node_id]
        children = [
            (direction, slide.exits[direction])
            for direction in DIRECTION_ORDER
            if direction in slide.exits
        ]

        for index, (direction, target) in enumerate(children):
            last = index == len(children) - 1
            branch = "└─" if last else "├─"
            label = f"{direction.value:>5} → {target}"
            line = f"{prefix}{branch} {label}"

            if target not in graph.nodes:
                lines.append(f"{line}  (missing)")
            elif target in path:
                lines.append(f"{line}  (cycle)")
            elif target in expanded:
                lines.append(f"{line}  (seen)")
            else:
                lines.append(line)
                expanded.add(target)
                walk(target, prefix + ("   " if last else "│  "), path | {target})

    walk(start, "", {start})

    unreachable = sorted(set(graph.nodes) - expanded)
    if unreachable:
        lines.append("")
        lines.append("unreachable: " + ", ".join(unreachable))

    return "\n".join(lines)
