"""Room grid and renderer for Shard's map overlay.

Slides declare exits, not coordinates. The map places each reachable room by
following exits from the starting slide, then draws the adjacent links. When a
world contradicts the grid, the room is still placed beside a linked
neighbour and only links that are physically adjacent become lines.
"""

from __future__ import annotations

from collections import deque

from rich.text import Text

from ..core.graph import DIRECTION_ORDER, Engine, SlideGraph
from ..core.models import Direction
from .theme import FG, GHOST, GREEN, MAGENTA, MUTED

BOX_W = 16
BOX_H = 3
GAP_X = 3
GAP_Y = 1
CELL_W = BOX_W + GAP_X
CELL_H = BOX_H + GAP_Y

DELTA = {
    Direction.UP: (0, -1),
    Direction.DOWN: (0, 1),
    Direction.LEFT: (-1, 0),
    Direction.RIGHT: (1, 0),
}


def room_name(node_id: str, max_len: int) -> str:
    name = " ".join(node_id.replace("_", " ").split())
    if len(name) > max_len:
        name = name[: max_len - 1].rstrip() + "…"
    return name


def layout_map(graph: SlideGraph) -> dict[str, tuple[int, int]]:
    """Place every reachable room on an integer grid."""
    start = graph.start_node_id
    if not start or start not in graph.nodes:
        return {}

    order: list[str] = []
    seen = {start}
    dq = deque([start])
    while dq:
        nid = dq.popleft()
        order.append(nid)
        slide = graph.nodes[nid]
        for d in DIRECTION_ORDER:
            target = slide.exits.get(d)
            if target and target in graph.nodes and target not in seen:
                seen.add(target)
                dq.append(target)

    pos: dict[str, tuple[int, int]] = {start: (0, 0)}
    occupied = {(0, 0)}

    def place_directional(seed: str) -> None:
        q = deque([seed])
        while q:
            nid = q.popleft()
            x, y = pos[nid]
            slide = graph.nodes[nid]
            for d in DIRECTION_ORDER:
                target = slide.exits.get(d)
                if not target or target not in graph.nodes or target in pos:
                    continue
                dx, dy = DELTA[d]
                cell = (x + dx, y + dy)
                if cell not in occupied:
                    pos[target] = cell
                    occupied.add(cell)
                    q.append(target)

    place_directional(start)

    def links(nid: str) -> list[tuple[str, tuple[int, int]]]:
        """Every edge touching nid, paired with the cell it asks nid to take."""
        found: list[tuple[str, tuple[int, int]]] = []
        slide = graph.nodes[nid]
        for d in DIRECTION_ORDER:
            dx, dy = DELTA[d]
            target = slide.exits.get(d)
            if target and target in pos:
                px, py = pos[target]
                found.append((target, (px - dx, py - dy)))
        for other in graph.nodes.values():
            if other.id == nid or other.id not in pos:
                continue
            for d in DIRECTION_ORDER:
                if other.exits.get(d) == nid:
                    dx, dy = DELTA[d]
                    px, py = pos[other.id]
                    found.append((other.id, (px + dx, py + dy)))
        return found

    def free_around(cell: tuple[int, int]) -> list[tuple[int, int]]:
        px, py = cell
        return [
            (px + dx, py + dy)
            for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0))
            if (px + dx, py + dy) not in occupied
        ]

    remaining = [n for n in order if n not in pos]
    while remaining:
        nid = remaining[0]
        touching = links(nid)
        anchors = [pos[nb] for nb, _ in touching] or list(pos.values())
        cx = sum(p[0] for p in anchors) / len(anchors)
        cy = sum(p[1] for p in anchors) / len(anchors)

        candidates = [cell for _, cell in touching if cell not in occupied]
        if not candidates:
            for nb, _ in touching:
                candidates.extend(free_around(pos[nb]))
        if not candidates:
            min_x = min(p[0] for p in pos.values())
            max_x = max(p[0] for p in pos.values())
            min_y = min(p[1] for p in pos.values())
            max_y = max(p[1] for p in pos.values())
            for radius in range(1, len(order) + 2):
                for py in range(min_y - radius, max_y + radius + 1):
                    for px in range(min_x - radius, max_x + radius + 1):
                        if (px, py) not in occupied:
                            candidates.append((px, py))
                if candidates:
                    break

        candidates.sort(
            key=lambda c: (abs(c[0] - cx) + abs(c[1] - cy), c[1], c[0])
        )
        cell = candidates[0]
        pos[nid] = cell
        occupied.add(cell)
        place_directional(nid)
        remaining = [n for n in order if n not in pos]

    return pos


def visible_rooms(engine: Engine) -> set[str]:
    """Visited rooms plus exits of visited rooms that were never entered."""
    graph = engine.graph
    visible = set(engine.visited)
    for nid in list(visible):
        slide = graph.nodes.get(nid)
        if not slide:
            continue
        for d in DIRECTION_ORDER:
            target = slide.exits.get(d)
            if target and target in graph.nodes:
                visible.add(target)
    return visible


def render_map(engine: Engine, positions: dict[str, tuple[int, int]]) -> Text:
    """Render the discovered part of the world as a grid of room boxes."""
    graph = engine.graph
    visited = set(engine.visited)
    visible = visible_rooms(engine) & set(positions)
    if not visible:
        return Text("")

    xs = [positions[n][0] for n in visible]
    ys = [positions[n][1] for n in visible]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    width = (max_x - min_x + 1) * CELL_W - GAP_X
    height = (max_y - min_y + 1) * CELL_H - GAP_Y
    canvas: list[list[tuple[str, str]]] = [
        [(" ", "") for _ in range(width)] for _ in range(height)
    ]

    def put(row: int, col: int, ch: str, style: str = "") -> None:
        if 0 <= row < height and 0 <= col < width:
            canvas[row][col] = (ch, style)

    def origin(nid: str) -> tuple[int, int]:
        x, y = positions[nid]
        return (x - min_x) * CELL_W, (y - min_y) * CELL_H

    for nid in sorted(visible, key=lambda n: (positions[n][1], positions[n][0])):
        bx, by = origin(nid)
        current = nid == engine.active_id
        if current:
            border = f"bold {MAGENTA}"
        elif nid in visited:
            border = MUTED
        else:
            border = GHOST

        for col in range(bx + 1, bx + BOX_W - 1):
            put(by, col, "─", border)
            put(by + BOX_H - 1, col, "─", border)
        put(by, bx, "╭", border)
        put(by, bx + BOX_W - 1, "╮", border)
        put(by + BOX_H - 1, bx, "╰", border)
        put(by + BOX_H - 1, bx + BOX_W - 1, "╯", border)
        for box_row in range(by + 1, by + BOX_H - 1):
            put(box_row, bx, "│", border)
            put(box_row, bx + BOX_W - 1, "│", border)

        marker = "◆" if current else ("●" if nid in visited else "○")
        marker_style = MAGENTA if current else (GREEN if nid in visited else MUTED)
        name_style = f"bold {FG}" if current else (FG if nid in visited else MUTED)
        name = room_name(nid, BOX_W - 5)
        label_row = by + 1
        put(label_row, bx + 1, " ", border)
        put(label_row, bx + 2, marker, marker_style)
        put(label_row, bx + 3, " ", border)
        for i in range(BOX_W - 5):
            ch = name[i] if i < len(name) else " "
            put(label_row, bx + 4 + i, ch, name_style if i < len(name) else border)

    pairs: set[tuple[str, str]] = set()
    for nid in visible:
        slide = graph.nodes[nid]
        x, y = positions[nid]
        for d in DIRECTION_ORDER:
            target = slide.exits.get(d)
            if target not in visible or target == nid or target not in positions:
                continue
            dx, dy = DELTA[d]
            if positions[target] == (x + dx, y + dy):
                first, second = sorted((nid, target))
                pairs.add((first, second))

    for a, b in sorted(pairs):
        (ax, ay), (bx_, by_) = positions[a], positions[b]
        if abs(ax - bx_) + abs(ay - by_) != 1:
            continue
        if ay == by_:
            left, right = (a, b) if ax < bx_ else (b, a)
            lx, ly = origin(left)
            rx, _ = origin(right)
            link_row = ly + 1
            put(link_row, lx + BOX_W - 1, "├", GHOST)
            put(link_row, rx, "┤", GHOST)
            for col in range(lx + BOX_W, rx):
                put(link_row, col, "─", GHOST)
        else:
            upper, lower = (a, b) if ay < by_ else (b, a)
            ux, uy = origin(upper)
            _, ly2 = origin(lower)
            col = ux + BOX_W // 2
            put(uy + BOX_H - 1, col, "┬", GHOST)
            put(uy + BOX_H, col, "│", GHOST)
            put(ly2, col, "┴", GHOST)

    out = Text()
    for row_index, canvas_row in enumerate(canvas):
        if row_index:
            out.append("\n")
        end = width
        while end > 0 and canvas_row[end - 1] == (" ", ""):
            end -= 1
        i = 0
        while i < end:
            style = canvas_row[i][1]
            j = i + 1
            while j < end and canvas_row[j][1] == style:
                j += 1
            out.append("".join(ch for ch, _ in canvas_row[i:j]), style=style or None)
            i = j
    return out
