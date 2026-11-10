from textual import events
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Container, Vertical, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Footer, Markdown, Static
from rich.text import Text

from ..core.graph import Engine
from ..core.models import Direction


# Tokyo Night palette
TOKYO = {
    "bg": "#1a1b26",
    "bg_dark": "#16161e",
    "bg_highlight": "#292e42",
    "fg": "#c0caf5",
    "fg_dark": "#a9b1d6",
    "fg_gutter": "#3b4261",
    "comment": "#565f89",
    "blue": "#7aa2f7",
    "cyan": "#7dcfff",
    "magenta": "#bb9af7",
    "purple": "#9d7cd8",
    "orange": "#ff9e64",
    "yellow": "#e0af68",
    "green": "#9ece6a",
    "red": "#f7768e",
}

MAX_LABEL = 14


def _visible_len(markup: str) -> int:
    """Length of a rich-markup string as it appears on screen."""
    return len(Text.from_markup(markup).plain)


def _center(markup: str, width: int) -> str:
    padding = max(0, width - _visible_len(markup))
    left = padding // 2
    return " " * left + markup + " " * (padding - left)


def _rjust(markup: str, width: int) -> str:
    return " " * max(0, width - _visible_len(markup)) + markup


def _ljust(markup: str, width: int) -> str:
    return markup + " " * max(0, width - _visible_len(markup))

HELP_TEXT = f"""\
[{TOKYO['cyan']}]Movement[/]

  ↑ ↓ ← → / h j k l   move through the writing
  b                   back
  r                   restart at the beginning

[{TOKYO['cyan']}]Reading[/]

  PageUp / PageDown   scroll a long slide
  mouse wheel         scroll a long slide

[{TOKYO['cyan']}]Other[/]

  ?   help     q   quit

[{TOKYO['comment']}]Arrows shown dim have no exit.
● visited   ○ not visited   ↩ came from there[/]
"""


class SlideBody(Markdown):
    """Main content area for the current slide."""


class NavigationHUD(Static):
    """Spatial navigation display."""


class StatusBar(Static):
    """Bottom status information."""


class HelpScreen(ModalScreen):
    """Keybinding reference overlay."""

    BINDINGS = [
        Binding("escape,question_mark,q", "dismiss", "Close"),
    ]

    def compose(self) -> ComposeResult:
        with Container(id="help-box"):
            with VerticalScroll(id="help-scroll"):
                yield Static(HELP_TEXT, id="help-text")

    def action_dismiss(self) -> None:
        self.dismiss()


class ShardApp(App):
    """Shard — Non-linear document explorer."""

    CSS = f"""
    Screen {{
        background: {TOKYO['bg']};
        color: {TOKYO['fg']};
    }}

    #main-container {{
        width: 90%;
        height: 90%;
        border: tall {TOKYO['bg_highlight']};
        background: {TOKYO['bg_dark']};
        padding: 1 2;
    }}

    #slide-area {{
        height: 1fr;
    }}

    #slide-scroll {{
        height: 1fr;
        padding: 0 2;
        scrollbar-size-vertical: 1;
        scrollbar-visibility: hidden;
    }}

    #slide-body {{
        width: 100%;
        height: auto;
        color: {TOKYO['fg']};
        padding: 1 2;
    }}

    #nav-area {{
        height: 9;
        padding: 0 1;
    }}

    #hud {{
        width: 100%;
        height: 7;
        content-align: center middle;
        color: {TOKYO['comment']};
        text-align: center;
    }}

    #status {{
        height: 1;
        color: {TOKYO['comment']};
        text-align: center;
        padding: 0 1;
    }}

    Footer {{
        background: {TOKYO['bg_dark']};
        color: {TOKYO['comment']};
    }}

    HelpScreen {{
        align: center middle;
        background: rgba(0, 0, 0, 0.7);
    }}

    #help-box {{
        width: 60;
        max-width: 90%;
        height: auto;
        max-height: 95%;
        border: round {TOKYO['bg_highlight']};
        background: {TOKYO['bg_dark']};
        padding: 0;
    }}

    #help-scroll {{
        width: 1fr;
        height: auto;
        max-height: 100%;
        padding: 1 3;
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
        Binding("question_mark", "help", "Help"),
        Binding("q", "quit", "Quit"),
    ]

    def __init__(self, engine: Engine):
        super().__init__()
        self.engine = engine
        self.title = "Shard"
        self._overflow = False

    def compose(self) -> ComposeResult:
        with Container(id="main-container"):
            with Vertical(id="slide-area"):
                with VerticalScroll(id="slide-scroll"):
                    yield SlideBody(id="slide-body")
            with Vertical(id="nav-area"):
                yield NavigationHUD(id="hud")
                yield StatusBar(id="status")
        yield Footer()

    def on_mount(self) -> None:
        self.render_state()

    def on_resize(self, event: events.Resize) -> None:
        self._render_hud()
        self.call_after_refresh(self._after_layout)

    def _after_layout(self) -> None:
        scroller = self.query_one("#slide-scroll", VerticalScroll)
        self._overflow = scroller.max_scroll_y > 1
        self._render_status()

    def render_state(self) -> None:
        self._render_hud()
        self._render_status()
        self.run_worker(
            self._update_content(self.engine.current_slide.content),
            group="slide-content",
            exclusive=True,
        )

    async def _update_content(self, content: str) -> None:
        body = self.query_one("#slide-body", SlideBody)
        await body.update(content)
        self.query_one("#slide-scroll", VerticalScroll).scroll_home(animate=False)
        self.call_after_refresh(self._after_layout)

    def _hud_width(self) -> int:
        return max(24, min(44, self.size.width - 14))

    def _render_hud(self) -> None:
        slide = self.engine.current_slide
        exits = slide.exits
        previous = self.engine.previous_id

        def label(direction: Direction) -> str:
            target = exits.get(direction)
            if not target:
                return ""

            name = target.replace("_", " ")
            if len(name) > MAX_LABEL:
                name = name[: MAX_LABEL - 1] + "…"

            if self.engine.is_visited(target):
                marker = f"[{TOKYO['green']}]●[/]"
            else:
                marker = f"[{TOKYO['fg_gutter']}]○[/]"

            text = f"{marker} [{TOKYO['blue']}]{name}[/]"
            if target == previous:
                text = f"[{TOKYO['comment']}]↩[/] {text}"
            return text

        up = label(Direction.UP)
        down = label(Direction.DOWN)
        left = label(Direction.LEFT)
        right = label(Direction.RIGHT)

        # Arrows (bright when available, dim when not)
        up_arrow = f"[bold {TOKYO['cyan']}]↑[/]" if up else f"[{TOKYO['fg_gutter']}]↑[/]"
        down_arrow = f"[bold {TOKYO['cyan']}]↓[/]" if down else f"[{TOKYO['fg_gutter']}]↓[/]"
        left_arrow = f"[bold {TOKYO['cyan']}]←[/]" if left else f"[{TOKYO['fg_gutter']}]←[/]"
        right_arrow = f"[bold {TOKYO['cyan']}]→[/]" if right else f"[{TOKYO['fg_gutter']}]→[/]"

        width = self._hud_width()
        half = width // 2
        left_width = max(8, half - 2)
        right_width = max(8, width - half - 1)

        left_cell = f"{left_arrow} {left}" if left else left_arrow
        right_cell = f"{right} {right_arrow}" if right else right_arrow
        center = f"[{TOKYO['magenta']}]◉[/]"

        lines = [
            _center(up, width) if up else "",
            _center(up_arrow, width),
            _rjust(left_cell, left_width) + f" {center} " + _ljust(right_cell, right_width),
            _center(down_arrow, width),
            _center(down, width) if down else "",
        ]

        if not exits:
            lines.append("")
            lines.append(
                _center(
                    f"[{TOKYO['yellow']}]end of this path · press b to go back[/]",
                    width,
                )
            )

        self.query_one("#hud", NavigationHUD).update("\n".join(lines))

    def _render_status(self) -> None:
        depth = len(self.engine.history)
        exit_count = len(self.engine.current_slide.exits)
        previous = self.engine.previous_id
        narrow = self.size.width < 70

        parts = []
        if exit_count:
            parts.append(f"{exit_count} path{'s' if exit_count != 1 else ''}")
        parts.append(f"depth {depth}")
        if previous and not narrow:
            parts.append(f"from {previous.replace('_', ' ')}")
        if self._overflow:
            parts.append("PgDn scroll" if narrow else "PageDown to scroll")

        self.query_one("#status", StatusBar).update(
            f"[{TOKYO['comment']}]{'  ·  '.join(parts)}[/]"
        )

    def _try_move(self, direction: Direction) -> None:
        if self._in_modal():
            return
        if self.engine.navigate(direction):
            self.render_state()

    def _in_modal(self) -> bool:
        return len(self.screen_stack) > 1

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
