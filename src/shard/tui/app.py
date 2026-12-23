"""Textual TUI for Shard."""

from __future__ import annotations

import threading
import time
from typing import TYPE_CHECKING

from rich.console import Console
from rich.text import Text
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, ScrollableContainer, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Markdown, Static

from ..core.graph import Engine
from ..core.models import Direction
from .map import layout_map, render_map
from .soul import (
    PLAYBACK_SPEED,
    SHARD_SOUL_THEME,
    SOUL_AVAILABLE,
    CancelledClock,
    MarkupError,
    PlaybackCancelled,
    RenderContext,
    SoulOutput,
    SoulStage,
    parse_markdown,
    play_document,
    strip_directives,
)

if TYPE_CHECKING:
    from soul.document import Document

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
    SELECTION,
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


class HelpScreen(ModalScreen[None]):
    BINDINGS = [
        Binding("escape,question_mark,q", "dismiss", "Close"),
        Binding("ctrl+c", "app.quit", "Quit", show=False, priority=True),
    ]

    SECTIONS: list[tuple[str, list[tuple[str, str]]]] = [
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
        sections: list[tuple[str, list[tuple[str, str]]]] = []
        for section, rows in self.SECTIONS:
            rows = list(rows)
            if section == "Reading" and getattr(self.app, "use_soul", False):
                rows.extend(
                    [
                        ("space", "skip the playback"),
                        ("s", "replay this slide"),
                    ]
                )
            sections.append((section, rows))
        t = Text()
        for section, rows in sections:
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

    async def action_dismiss(self, result: None = None) -> None:
        self.dismiss(result)


class MapScreen(ModalScreen[None]):
    BINDINGS = [
        Binding("escape,tab,q", "dismiss", "Close"),
        Binding("ctrl+c", "app.quit", "Quit", show=False, priority=True),
    ]

    def __init__(
        self,
        engine: Engine,
        world_name: str,
        positions: dict[str, tuple[int, int]],
    ) -> None:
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

    def on_mount(self) -> None:
        self.query_one("#map-scroll", ScrollableContainer).focus()

    def scroll_direction(self, direction: Direction) -> None:
        scroller = self.query_one("#map-scroll", ScrollableContainer)
        if direction is Direction.UP:
            scroller.scroll_up(animate=False)
        elif direction is Direction.DOWN:
            scroller.scroll_down(animate=False)
        elif direction is Direction.LEFT:
            scroller.scroll_left(animate=False)
        else:
            scroller.scroll_right(animate=False)

    def compose(self) -> ComposeResult:
        with Horizontal(id="map-topbar"):
            yield Static(self._brand(), id="map-brand")
            yield Static(self._meta(), id="map-meta")
        yield Static(id="map-rule-top")
        with ScrollableContainer(id="map-scroll"):
            yield Static(render_map(self.engine, self.positions), id="map-canvas")
        yield Static(id="map-rule-bottom")
        with Horizontal(id="map-foot"):
            yield Static(self._legend(), id="map-legend")
            yield Static(self._keys(), id="map-keys")

    async def action_dismiss(self, result: None = None) -> None:
        self.dismiss(result)


# --------------------------------------------------------------------------
# app


class ShardApp(App[None]):
    CSS = f"""
    Screen {{
        background: {BG};
        color: {FG};
        & > .screen--selection {{
            background: {SELECTION};
            color: {FG};
        }}
    }}

    Input {{
        & > .input--selection {{
            background: {SELECTION};
            color: {FG};
        }}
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

    .soul-stage {{
        text-wrap: nowrap;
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
        width: 100%;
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
        text-wrap: nowrap;
    }}

    #map-foot {{
        height: 1;
        margin: 1 2 0 2;
    }}

    #map-legend {{
        width: 1fr;
        text-wrap: nowrap;
        overflow: hidden;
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
        Binding("space", "skip", "Skip", show=False, priority=True),
        Binding("s", "replay", "Replay", show=False, priority=True),
        Binding("tab", "map", "Map", show=False, priority=True),
        Binding("question_mark", "help", "Help"),
        Binding("q", "quit", "Quit"),
        Binding("ctrl+c", "quit", "Quit", show=False, priority=True),
    ]

    def __init__(
        self,
        engine: Engine,
        world_name: str = "world",
        *,
        soul: bool | None = None,
    ) -> None:
        super().__init__()
        self.engine = engine
        self.world_name = world_name
        self.use_soul = SOUL_AVAILABLE if soul is None else bool(soul and SOUL_AVAILABLE)
        self.title = "shard"
        self.sub_title = world_name
        self._overflow = False
        self._map_positions = layout_map(engine.graph)
        self._generation = 0
        self._cancel = threading.Event()
        self._playing = False
        self._played: set[str] = set()
        self._ui_ready = False
        self._last_size: tuple[int, int] | None = None
        self._last_follow = 0.0
        self._soul_error: str | None = None

    def compose(self) -> ComposeResult:
        with Horizontal(id="topbar"):
            yield Static(id="brand")
            yield Static(id="trail")
        yield Static(id="rule-top")
        with VerticalScroll(id="slide-scroll"):
            if self.use_soul:
                yield SoulStage(id="slide-body", classes="soul-stage")
            else:
                yield SlideBody(id="slide-body")
        yield Static(id="rule-bottom")
        yield Static(id="compass")
        with Horizontal(id="status"):
            yield Static(id="keys")
            yield Static(id="stats")

    def on_mount(self) -> None:
        self.render_state()

    def on_unmount(self) -> None:
        self._cancel_playback()

    def on_resize(self) -> None:
        if self.use_soul and self._ui_ready:
            size = (self.size.width, self.size.height)
            if size != self._last_size:
                self._last_size = size
                self._cancel_playback()
                self._play_slide(instant=True)
        self.render_chrome()
        self.call_after_refresh(self._after_layout)

    def _after_layout(self) -> None:
        scroller = self.query_one("#slide-scroll", VerticalScroll)
        self._overflow = scroller.max_scroll_y > 1
        self._render_status()

    # ---- rendering

    def render_state(self) -> None:
        if not self._ui_ready:
            self._ui_ready = True
            self._last_size = (self.size.width, self.size.height)
        self.render_chrome()
        if self.use_soul:
            self._start_current_slide()
            return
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
        body = self.query_one("#slide-body")
        if not isinstance(body, SlideBody):
            return
        await body.update(strip_directives(content))
        self.query_one("#slide-scroll", VerticalScroll).scroll_home(animate=False)
        self.call_after_refresh(self._after_layout)

    # ---- Soul playback

    @property
    def generation(self) -> int:
        return self._generation

    @property
    def playing(self) -> bool:
        return self._playing

    def _cancel_playback(self) -> None:
        self._cancel.set()
        self._generation += 1
        self._cancel = threading.Event()
        self._playing = False

    def _warn(self, message: str) -> None:
        self._soul_error = message

    def show_output(self, stage: SoulStage, screen: Text, generation: int) -> None:
        """Paint an output frame only if its playback is still the current one."""
        if generation != self._generation:
            return
        stage.show(screen, self._playing)

    def _start_current_slide(self) -> None:
        slide_id = self.engine.active_id
        instant = slide_id in self._played
        self._played.add(slide_id)
        self._play_slide(instant=instant)

    def _play_slide(self, *, instant: bool) -> None:
        assert SHARD_SOUL_THEME is not None
        self._cancel_playback()
        generation = self._generation
        stage = self.query_one("#slide-body", SoulStage)
        console = Console(
            width=stage.content_width,
            force_terminal=False,
            color_system="truecolor",
            theme=SHARD_SOUL_THEME.rich_theme(),
            highlight=False,
        )
        content = self.engine.current_slide.content
        try:
            document = parse_markdown(content)
        except MarkupError as exc:
            message = Text(f"Soul could not read this slide.\n\n{exc}\n\n", style=YELLOW)
            message.append(content, style=INK)
            stage.show(message)
            self._playing = False
            self._render_status()
            return

        output = SoulOutput(self, stage, console, generation)
        context = RenderContext(
            output=output,
            theme=SHARD_SOUL_THEME,
            clock=CancelledClock(self._cancel),
            instant=instant,
            speed=PLAYBACK_SPEED,
            fps=30,
            warn=self._warn,
        )

        if instant:
            play_document(document, context)
            self._playing = False
            self._render_status()
            self.call_after_refresh(self._scroll_home)
            self.call_after_refresh(self._after_layout)
            return

        self._playing = True
        self._render_status()
        self.run_worker(
            lambda: self._run_playback(document, context, generation),
            thread=True,
            group="soul-playback",
            exclusive=True,
        )

    def _run_playback(
        self,
        document: Document,
        context: RenderContext,
        generation: int,
    ) -> None:
        try:
            play_document(document, context)
        except PlaybackCancelled:
            return
        except Exception as exc:  # never let a bad effect kill the app
            try:
                self.call_from_thread(self._playback_failed, str(exc))
            except Exception:
                pass
            return
        if generation == self._generation:
            try:
                self.call_from_thread(self._finish_playback, generation)
            except Exception:
                pass

    def _playback_failed(self, message: str) -> None:
        self._soul_error = message
        self._playing = False
        self._render_status()

    def _finish_playback(self, generation: int) -> None:
        if generation != self._generation:
            return
        self._playing = False
        self._render_status()
        self.call_after_refresh(self._after_layout)

    def follow_output(self) -> None:
        now = time.monotonic()
        if now - self._last_follow < 0.08:
            return
        self._last_follow = now
        self.call_after_refresh(self._scroll_end)

    def _scroll_end(self) -> None:
        try:
            self.query_one("#slide-scroll", VerticalScroll).scroll_end(animate=False)
        except Exception:
            pass

    def _scroll_home(self) -> None:
        try:
            self.query_one("#slide-scroll", VerticalScroll).scroll_home(animate=False)
        except Exception:
            pass

    def _settle(self) -> None:
        if self._playing:
            self._cancel_playback()
            self._play_slide(instant=True)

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
        pairs = []
        if self.use_soul:
            pairs.append(("space", "skip") if self._playing else ("s", "replay"))
        pairs.extend(
            [("b", "back"), ("r", "restart"), ("tab", "map"), ("?", "help"), ("q", "quit")]
        )
        keys = Text()
        for i, (key, label) in enumerate(pairs):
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
        if self._playing:
            stats.append("  ·  ", style=GHOST)
            stats.append("soul playing", style=YELLOW)
        if self._soul_error:
            stats.append("  ·  ", style=GHOST)
            stats.append("soul error", style=YELLOW)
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

    def action_skip(self) -> None:
        if self._in_modal() or not self._playing:
            return
        self._cancel_playback()
        self._play_slide(instant=True)

    def action_replay(self) -> None:
        if self._in_modal() or not self.use_soul:
            return
        self._cancel_playback()
        self._played.discard(self.engine.active_id)
        self._play_slide(instant=False)

    def _try_move(self, direction: Direction) -> None:
        if isinstance(self.screen, MapScreen):
            self.screen.scroll_direction(direction)
            return
        if self._in_modal():
            return
        if self.use_soul:
            if self.engine.current_slide.get_exit(direction) is None:
                return
            self._cancel_playback()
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
        if self._in_modal() or not self.engine.history:
            return
        if self.use_soul:
            self._cancel_playback()
        self.engine.back()
        self.render_state()

    def action_restart(self) -> None:
        if self._in_modal():
            return
        if self.use_soul:
            self._cancel_playback()
            self._played.clear()
        self.engine.restart()
        self.render_state()

    def action_scroll_up(self) -> None:
        if self._in_modal():
            return
        if self._playing:
            self.action_skip()
        self.query_one("#slide-scroll", VerticalScroll).scroll_page_up()

    def action_scroll_down(self) -> None:
        if self._in_modal():
            return
        if self._playing:
            self.action_skip()
        self.query_one("#slide-scroll", VerticalScroll).scroll_page_down()

    def action_help(self) -> None:
        if self._in_modal():
            return
        self._settle()
        self.push_screen(HelpScreen())

    def action_map(self) -> None:
        if isinstance(self.screen, MapScreen):
            self.pop_screen()
            return
        if self._in_modal():
            return
        self._settle()
        self.push_screen(MapScreen(self.engine, self.world_name, self._map_positions))
