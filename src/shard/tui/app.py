from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Container, Vertical
from textual.widgets import Footer, Static, Markdown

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


class SlideBody(Markdown):
    """Main content area for the current slide."""
    pass


class NavigationHUD(Static):
    """Spatial navigation display."""
    pass


class StatusBar(Static):
    """Bottom status information."""
    pass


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
        padding: 1 2;
        content-align: center middle;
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
        content-align: center middle;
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
    """

    BINDINGS = [
        Binding("up,k", "move_up", "Up", show=False),
        Binding("down,j", "move_down", "Down", show=False),
        Binding("left,h", "move_left", "Left", show=False),
        Binding("right,l", "move_right", "Right", show=False),
        Binding("b,backspace", "go_back", "Back"),
        Binding("q", "quit", "Quit"),
    ]

    def __init__(self, engine: Engine):
        super().__init__()
        self.engine = engine
        self.title = "Shard"

    def compose(self) -> ComposeResult:
        with Container(id="main-container"):
            with Vertical(id="slide-area"):
                yield SlideBody(id="slide-body")
            with Vertical(id="nav-area"):
                yield NavigationHUD(id="hud")
                yield StatusBar(id="status")
        yield Footer()

    def on_mount(self) -> None:
        self.render_state()

    def render_state(self) -> None:
        slide = self.engine.current_slide
        exits = slide.exits

        # Content
        body = self.query_one("#slide-body", SlideBody)
        body.update(slide.content)

        # Destination labels
        def label(direction: Direction) -> str:
            target = exits.get(direction)
            if not target:
                return ""
            return target.replace("_", " ")

        up = label(Direction.UP)
        down = label(Direction.DOWN)
        left = label(Direction.LEFT)
        right = label(Direction.RIGHT)

        # Arrows (bright when available, dim when not)
        up_arrow = f"[bold {TOKYO['cyan']}]↑[/]" if up else f"[{TOKYO['fg_gutter']}]↑[/]"
        down_arrow = f"[bold {TOKYO['cyan']}]↓[/]" if down else f"[{TOKYO['fg_gutter']}]↓[/]"
        left_arrow = f"[bold {TOKYO['cyan']}]←[/]" if left else f"[{TOKYO['fg_gutter']}]←[/]"
        right_arrow = f"[bold {TOKYO['cyan']}]→[/]" if right else f"[{TOKYO['fg_gutter']}]→[/]"

        up_label = f"[{TOKYO['blue']}]{up}[/]" if up else ""
        down_label = f"[{TOKYO['blue']}]{down}[/]" if down else ""
        left_label = f"[{TOKYO['blue']}]{left}[/]" if left else ""
        right_label = f"[{TOKYO['blue']}]{right}[/]" if right else ""

        # Spatial layout
        lines = []

        # Up
        if up:
            lines.append(f"          {up_label}")
            lines.append(f"            {up_arrow}")
        else:
            lines.append("")
            lines.append(f"            {up_arrow}")

        # Middle
        center = f"[{TOKYO['magenta']}]●[/]"
        mid = f"{left_arrow}  {left_label}   {center}   {right_label}  {right_arrow}"
        lines.append(mid)

        # Down
        if down:
            lines.append(f"            {down_arrow}")
            lines.append(f"          {down_label}")
        else:
            lines.append(f"            {down_arrow}")
            lines.append("")

        hud = self.query_one("#hud", NavigationHUD)
        hud.update("\n".join(lines))

        # Status line
        status = self.query_one("#status", StatusBar)
        depth = len(self.engine.history)
        exit_count = len(exits)

        if exit_count == 0:
            status_text = f"[{TOKYO['comment']}]end of this path  ·  depth {depth}[/]"
        else:
            status_text = f"[{TOKYO['comment']}]{exit_count} path{'s' if exit_count != 1 else ''}  ·  depth {depth}[/]"

        status.update(status_text)

    def _try_move(self, direction: Direction) -> None:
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
        if self.engine.back():
            self.render_state()
