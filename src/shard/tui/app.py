"""Textual TUI for Shard."""

from __future__ import annotations

from rich.text import Text
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Markdown, Static

from ..core.graph import Engine
from ..core.models import Direction
from .map import layout_map, render_map
from .theme import (
    BG,
    BG_SOFT,
    BLUE,
    CYAN,
    FG,
    GHOST,
    GREEN,
    INK,
    MAGENTA,
    MUTED,
    RULE,
    YELLOW,
)

LABEL_MAX = 14


# --------------------------------------------------------------------------
# small text layout helpers


def _center(text: Text, width: int) -> Text:
    pad = max(0, width - len(text.plain))
    left = pad // 2
    return Text(" " * left) + text + Text(" " * (pad - left))


def _rjust(text: Text, width: int) -> Text:
    return Text(" " * max(0, width - len(text.plain))) + text


def _ljust(text: Text, width: int) -> Text:
    return text + Text(" " * max(0, width - len(text.plain)))


def _label(engine: Engine, target: str) -> Text:
    name = " ".join(target.replace("_", " ").split())
    if len(name) > LABEL_MAX:
        name = name[: LABEL_MAX - 1].rstrip() + "…"
    t = Text()
    if engine.is_visited(target):
        t.append("● ", style=GREEN)
        t.append(name, style=FG)
    else:
        t.append("○ ", style=MUTED)
        t.append(name, style=MUTED)
    return t


def _arrow(active: bool, glyph: str) -> Text:
    return Text(glyph, style=f"bold {CYAN}" if active else GHOST)


def compass(engine: Engine) -> Text:
    """Three-line spatial compass: up / left ◆ right / down."""
    slide = engine.current_slide
    exits = slide.exits

    def one(direction: Direction, glyph: str) -> Text:
        target = exits.get(direction)
        if not target:
            return _arrow(False, glyph)
        t = Text()
        t.append_text(_arrow(True, glyph))
        t.append("  ")
        t.append_text(_label(engine, target))
        return t

    up = one(Direction.UP, "↑")
    down = one(Direction.DOWN, "↓")

    left_target = exits.get(Direction.LEFT)
    right_target = exits.get(Direction.RIGHT)

    cell = LABEL_MAX + 4
    if left_target:
        left = Text()
        left.append_text(_arrow(True, "←"))
        left.append(" ")
        left.append_text(_label(engine, left_target))
    else:
        left = _arrow(False, "←")
    if right_target:
        right = Text()
        right.append_text(_label(engine, right_target))
        right.append(" ")
        right.append_text(_arrow(True, "→"))
    else:
        right = _arrow(False, "→")

    centre = Text("◆", style=f"bold {MAGENTA}")
    mid = _rjust(left, cell) + Text("   ") + centre + Text("   ") + _ljust(right, cell)

    inner = cell * 2 + 3 + 1 + 3
    centre_col = cell + 3  # column of the diamond in the middle row
    inner = max(inner, centre_col + len(up.plain), centre_col + len(down.plain))

    up_line = Text(" " * centre_col) + up
    down_line = Text(" " * centre_col) + down
    up_line.append(" " * max(0, inner - len(up_line.plain)))
    down_line.append(" " * max(0, inner - len(down_line.plain)))
    lines = [up_line, _center(mid, inner), down_line]
    out = Text()
    for i, line in enumerate(lines):
        if i:
            out.append("\n")
        out.append_text(line)
    return out


# --------------------------------------------------------------------------
# screens and widgets


class SlideBody(Markdown):
    """Main content area for the current slide."""


class HelpScreen(ModalScreen):
    BINDINGS = [Binding("escape,question_mark,q", "dismiss", "Close")]

    HELP = [
        ("Movement", [
            ("↑ ↓ ← →  /  h j k l", "move through the writing"),
            ("b  /  backspace", "go back the way you came"),
            ("r", "restart at the beginning"),
        ]),
        ("Reading", [
            ("PageUp  /  PageDown", "scroll a long slide"),
            ("mouse wheel", "scroll a long slide"),
        ]),
        ("Other", [
            ("tab", "map of the world"),
            ("?", "this help"),
            ("q", "quit"),
        ]),
    ]

    def compose(self) -> ComposeResult:
        with VerticalScroll(id="help-box"):
            yield Static(self._help_text(), id="help-text")

    def _help_text(self) -> Text:
        t = Text()
        for section, rows in self.HELP:
            if t.plain:
                t.append("\n")
            t.append(section + "\n", style=f"bold {CYAN}")
            for key, desc in rows:
                t.append("  ")
                t.append(f"{key:<22}", style=FG)
                t.append(desc + "\n", style=MUTED)
        t.append("\n")
        t.append("●", style=GREEN)
        t.append(" visited   ", style=MUTED)
        t.append("○", style=MUTED)
        t.append(" not visited   ", style=MUTED)
        t.append("◆", style=MAGENTA)
        t.append(" you are here", style=MUTED)
        return t

    def action_dismiss(self) -> None:
        self.dismiss()


class MapScreen(ModalScreen):
    BINDINGS = [Binding("escape,tab,q", "dismiss", "Close")]

    def __init__(self, engine: Engine, world_name: str, positions):
        super().__init__()
        self.engine = engine
        self.world_name = world_name
        self.positions = positions

    def _brand(self) -> Text:
        t = Text()
        t.append("map", style=f"bold {BLUE}")
        t.append("  ")
        t.append(self.world_name, style=MUTED)
        return t

    def _meta(self) -> Text:
        t = Text()
        t.append(f"{len(self.engine.visited)}/{len(self.engine.graph.nodes)}", style=INK)
        t.append(" visited", style=MUTED)
        return t

    def _legend(self) -> Text:
        t = Text()
        t.append("●", style=GREEN)
        t.append(" visited", style=MUTED)
        t.append("   ")
        t.append("○", style=MUTED)
        t.append(" not visited", style=MUTED)
        t.append("   ")
        t.append("◆", style=MAGENTA)
        t.append(" here", style=MUTED)
        return t

    def _keys(self) -> Text:
        t = Text()
        t.append("tab", style=INK)
        t.append(" close", style=MUTED)
        return t

    def compose(self) -> ComposeResult:
        with Horizontal(id="map-topbar"):
            yield Static(self._brand(), id="map-brand")
            yield Static(self._meta(), id="map-meta")
        yield Static(id="map-rule-top")
        with VerticalScroll(id="map-scroll"):
            yield Static(render_map(self.engine, self.positions), id="map-canvas")
        yield Static(id="map-rule-bottom")
        with Horizontal(id="map-foot"):
            yield Static(self._legend(), id="map-legend")
            yield Static(self._keys(), id="map-keys")

    def action_dismiss(self) -> None:
        self.dismiss()


# --------------------------------------------------------------------------
# app


class ShardApp(App):
    CSS = f"""
    Screen {{
        background: {BG};
        color: {FG};
    }}

    #topbar {{
        height: 1;
        margin: 1 2 0 2;
    }}

    #brand {{
        width: 1fr;
    }}

    #trail {{
        width: auto;
        text-align: right;
    }}

    #rule-top {{
        height: 1;
        margin: 0 2;
        border-top: solid {RULE};
    }}

    #slide-scroll {{
        height: 1fr;
        align-horizontal: center;
        padding: 1 0 0 0;
        scrollbar-size-vertical: 1;
        scrollbar-visibility: hidden;
    }}

    #slide-body {{
        width: 100%;
        max-width: 80;
        padding: 0 2 2 2;
        height: auto;
        color: {INK};
    }}

    #slide-body MarkdownH1 {{
        text-align: center;
        color: {FG};
        text-style: bold;
        margin: 0 0 2 0;
        padding: 0;
    }}

    #slide-body MarkdownH2 {{
        color: {MAGENTA};
        text-style: bold;
        margin: 1 0 0 0;
    }}

    #slide-body MarkdownH3 {{
        color: {CYAN};
        text-style: bold;
    }}

    #slide-body MarkdownParagraph {{
        color: {INK};
        margin: 0 0 1 0;
    }}

    #slide-body MarkdownBlock {{
        &:dark > .code_inline {{
            background: transparent;
            color: {CYAN};
        }}
    }}

    #slide-body MarkdownBulletList,
    #slide-body MarkdownOrderedList {{
        margin: 0 0 1 0;
    }}

    #slide-body MarkdownBulletList MarkdownParagraph,
    #slide-body MarkdownOrderedList MarkdownParagraph {{
        margin: 0;
    }}

    #slide-body MarkdownHorizontalRule {{
        border-bottom: solid {RULE};
    }}

    #slide-body MarkdownBlockQuote {{
        background: transparent;
        border-left: solid {MUTED};
        padding: 0 0 0 2;
    }}

    #slide-body MarkdownBlockQuote MarkdownParagraph {{
        color: {MUTED};
    }}

    #slide-body MarkdownFence {{
        background: {BG_SOFT};
        color: {INK};
        padding: 0 1;
    }}

    #rule-bottom {{
        height: 1;
        margin: 0 2;
        border-top: solid {RULE};
    }}

    #compass {{
        height: 3;
        width: 1fr;
        content-align: center middle;
        text-align: center;
        margin: 1 0 0 0;
    }}

    #status {{
        height: 1;
        margin: 1 2 0 2;
    }}

    #keys {{
        width: 1fr;
    }}

    #stats {{
        width: auto;
        text-align: right;
    }}

    MapScreen {{
        background: {BG};
    }}

    #map-topbar {{
        height: 1;
        margin: 1 2 0 2;
    }}

    #map-brand {{
        width: 1fr;
    }}

    #map-meta {{
        width: auto;
        text-align: right;
    }}

    #map-rule-top, #map-rule-bottom {{
        height: 1;
        margin: 0 2;
        border-top: solid {RULE};
    }}

    #map-scroll {{
        height: 1fr;
        align-horizontal: center;
        align-vertical: middle;
        padding: 1 0;
        scrollbar-size-vertical: 1;
        scrollbar-visibility: hidden;
    }}

    #map-canvas {{
        width: auto;
        height: auto;
    }}

    #map-foot {{
        height: 1;
        margin: 1 2 0 2;
    }}

    #map-legend {{
        width: 1fr;
    }}

    #map-keys {{
        width: auto;
        text-align: right;
    }}

    HelpScreen {{
        align: center middle;
        background: rgba(0, 0, 0, 0.6);
    }}

    #help-box {{
        width: 58;
        max-width: 90%;
        height: auto;
        max-height: 85%;
        border: round {RULE};
        background: {BG_SOFT};
        padding: 1 2;
        scrollbar-size-vertical: 1;
    }}

    #help-text {{
        width: 100%;
        height: auto;
    }}
    """

    BINDINGS = [
        Binding("up,k", "move_up", "Up", show=False, priority=True),
        Binding("down,j", "move_down", "Down", show=False, priority=True),
        Binding("left,h", "move_left", "Left", show=False, priority=True),
        Binding("right,l", "move_right", "Right", show=False, priority=True),
        Binding("pageup", "scroll_up", "Scroll up", show=False),
        Binding("pagedown", "scroll_down", "Scroll down", show=False),
        Binding("b,backspace", "go_back", "Back"),
        Binding("r", "restart", "Restart"),
        Binding("tab", "map", "Map", show=False, priority=True),
        Binding("question_mark", "help", "Help"),
        Binding("q", "quit", "Quit"),
    ]

    def __init__(self, engine: Engine, world_name: str = "world"):
        super().__init__()
        self.engine = engine
        self.world_name = world_name
        self.title = "shard"
        self.sub_title = world_name
        self._overflow = False
        self._map_positions = layout_map(engine.graph)

    def compose(self) -> ComposeResult:
        with Horizontal(id="topbar"):
            yield Static(id="brand")
            yield Static(id="trail")
        yield Static(id="rule-top")
        with VerticalScroll(id="slide-scroll"):
            yield SlideBody(id="slide-body")
        yield Static(id="rule-bottom")
        yield Static(id="compass")
        with Horizontal(id="status"):
            yield Static(id="keys")
            yield Static(id="stats")

    def on_mount(self) -> None:
        self.render_state()

    def on_resize(self) -> None:
        self.render_chrome()
        self.call_after_refresh(self._after_layout)

    def _after_layout(self) -> None:
        scroller = self.query_one("#slide-scroll", VerticalScroll)
        self._overflow = scroller.max_scroll_y > 1
        self._render_status()

    # ---- rendering

    def render_state(self) -> None:
        self.render_chrome()
        self.run_worker(
            self._update_content(self.engine.current_slide.content),
            group="slide-content",
            exclusive=True,
        )

    def render_chrome(self) -> None:
        self._render_brand()
        self._render_trail()
        self._render_compass()
        self._render_status()

    async def _update_content(self, content: str) -> None:
        body = self.query_one("#slide-body", SlideBody)
        await body.update(content)
        self.query_one("#slide-scroll", VerticalScroll).scroll_home(animate=False)
        self.call_after_refresh(self._after_layout)

    def _render_brand(self) -> None:
        t = Text()
        t.append("shard", style=f"bold {BLUE}")
        t.append("  ")
        t.append(self.world_name, style=MUTED)
        self.query_one("#brand", Static).update(t)

    def _render_trail(self) -> None:
        path = self.engine.history + [self.engine.active_id]
        names = [" ".join(node.replace("_", " ").split()) for node in path]
        names = [name if len(name) <= 18 else name[:17].rstrip() + "…" for name in names]
        hidden = 0
        if len(names) > 4:
            hidden = len(names) - 3
            names = names[-3:]
        t = Text()
        if hidden:
            t.append("…  ", style=MUTED)
        for i, name in enumerate(names):
            if i:
                t.append("  ›  ", style=GHOST)
            current = i == len(names) - 1
            t.append(name, style=FG if current else MUTED)
        self.query_one("#trail", Static).update(t)

    def _render_compass(self) -> None:
        self.query_one("#compass", Static).update(compass(self.engine))

    def _render_status(self) -> None:
        keys = Text()
        for i, (key, label) in enumerate(
            [("b", "back"), ("r", "restart"), ("tab", "map"), ("?", "help"), ("q", "quit")]
        ):
            if i:
                keys.append("   ")
            keys.append(key, style=INK)
            keys.append(f" {label}", style=MUTED)
        self.query_one("#keys", Static).update(keys)

        total = len(self.engine.graph.nodes)
        seen = len(self.engine.visited)
        depth = len(self.engine.history)
        stats = Text()
        stats.append(f"step {depth}", style=MUTED)
        stats.append("  ·  ", style=GHOST)
        stats.append(f"{seen}/{total} visited", style=MUTED)
        if not self.engine.current_slide.exits:
            stats.append("  ·  ", style=GHOST)
            stats.append("end of the path", style=YELLOW)
        if self._overflow:
            stats.append("  ·  ", style=GHOST)
            stats.append("PageDown to scroll", style=YELLOW)
        self.query_one("#stats", Static).update(stats)

    # ---- actions

    def _in_modal(self) -> bool:
        return len(self.screen_stack) > 1

    def _try_move(self, direction: Direction) -> None:
        if self._in_modal():
            return
        if self.engine.navigate(direction):
            self.render_state()

    def action_move_up(self) -> None:
        self._try_move(Direction.UP)

    def action_move_down(self) -> None:
        self._try_move(Direction.DOWN)

    def action_move_left(self) -> None:
        self._try_move(Direction.LEFT)

    def action_move_right(self) -> None:
        self._try_move(Direction.RIGHT)

    def action_go_back(self) -> None:
        if self._in_modal():
            return
        if self.engine.back():
            self.render_state()

    def action_restart(self) -> None:
        if self._in_modal():
            return
        self.engine.restart()
        self.render_state()

    def action_scroll_up(self) -> None:
        if self._in_modal():
            return
        self.query_one("#slide-scroll", VerticalScroll).scroll_page_up()

    def action_scroll_down(self) -> None:
        if self._in_modal():
            return
        self.query_one("#slide-scroll", VerticalScroll).scroll_page_down()

    def action_help(self) -> None:
        if not self._in_modal():
            self.push_screen(HelpScreen())

    def action_map(self) -> None:
        if isinstance(self.screen, MapScreen):
            self.pop_screen()
            return
        if not self._in_modal():
            self.push_screen(
                MapScreen(self.engine, self.world_name, self._map_positions)
            )
