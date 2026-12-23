"""Soul playback inside Shard's reading column.

Soul is optional. When `soul-cli` is importable, slides are parsed into
directive-aware blocks and played with Soul's effects; when it is not, Shard
falls back to its plain Markdown body. Nothing in this module is imported by
the CLI's non-TUI commands.
"""

from __future__ import annotations

import threading
import time
from typing import TYPE_CHECKING, Protocol

from rich.cells import cell_len
from rich.console import Console
from rich.style import Style
from rich.text import Span, Text
from textual.widgets import Static

from ..core.markup import strip_soul_markup
from .theme import BG_SOFT, CYAN, FG, INK, MAGENTA, MUTED, RULE, YELLOW

if TYPE_CHECKING:
    from soul.document import Block as Block
    from soul.document import Directive as Directive
    from soul.document import Document as Document
    from soul.effects.base import RenderContext as RenderContext
    from soul.effects.blink import BlinkEffect as BlinkEffect
    from soul.effects.pause import PauseEffect as PauseEffect
    from soul.effects.registry import resolve as resolve
    from soul.effects.typewriter import TypeWriterEffect as TypeWriterEffect
    from soul.output import Capabilities as Capabilities
    from soul.parse import MarkupError as MarkupError
    from soul.parse import parse_markdown as parse_markdown
    from soul.theme import Theme as Theme


    SOUL_AVAILABLE: bool
else:
    try:  # Soul is an optional companion package, not a hard dependency.
        from soul.document import Block, Directive, Document
        from soul.effects.base import RenderContext
        from soul.effects.blink import BlinkEffect
        from soul.effects.pause import PauseEffect
        from soul.effects.registry import resolve
        from soul.effects.typewriter import TypeWriterEffect
        from soul.output import Capabilities
        from soul.parse import MarkupError, parse_markdown
        from soul.theme import Theme

        SOUL_AVAILABLE = True
    except Exception:  # pragma: no cover - exercised only when Soul is absent
        SOUL_AVAILABLE = False
        Block = Directive = Document = RenderContext = object
        Capabilities = object
        MarkupError = ValueError
        Theme = object

        def parse_markdown(source: str) -> object:
            raise RuntimeError("soul-cli is not installed")

        def resolve(name: str) -> None:
            return None

        class _MissingEffect:
            def play(self, *args: object, **kwargs: object) -> None:
                return None

        BlinkEffect = PauseEffect = TypeWriterEffect = _MissingEffect


def strip_directives(markdown: str) -> str:
    """Remove Soul directive fences and inline tags for the plain fallback.

    The prose inside each fence and inline tag is kept. Code fences and inline
    code are left untouched.
    """
    return strip_soul_markup(markdown)


PLAYBACK_SPEED = 1.6

SHARD_SOUL_THEME: Theme | None

if SOUL_AVAILABLE:
    # Soul resolves semantic names through this theme. Keep Shard's palette.
    SHARD_SOUL_THEME = Theme(
        name="shard",
        body=INK,
        heading=f"bold {FG}",
        quote=f"italic {MUTED}",
        code_inline=CYAN,
        code_block=INK,
        rule=RULE,
        bullet=MUTED,
        fade_from=BG_SOFT,
        fade_to=FG,
        highlight=YELLOW,
        title=f"bold {FG}",
        author=f"italic {MUTED}",
        scene=f"bold {CYAN}",
        speaker=f"bold {YELLOW}",
    )
else:  # pragma: no cover - only used without Soul
    SHARD_SOUL_THEME = None


# --------------------------------------------------------------------------
# Shard-flavoured block layout


def _wrap(text: Text, console: Console, width: int) -> list[Text]:
    lines = text.wrap(console, max(10, width), overflow="fold")
    for line in lines:
        line.rstrip()
    return list(lines) or [Text("")]


def _styled(text: Text, style: str) -> Text:
    styled = text.copy()
    styled.style = style
    return styled


def _centre(lines: list[Text], width: int) -> list[Text]:
    centred: list[Text] = []
    for line in lines:
        pad = max(0, (width - cell_len(line.plain)) // 2)
        if not pad:
            centred.append(line)
            continue
        shifted = Text(" " * pad)
        shifted.append_text(line)
        centred.append(shifted)
    return centred


def _prefix(prefix: str, line: Text, style: str) -> Text:
    prefixed = Text(prefix, style=style)
    prefixed.append_text(line)
    return prefixed


def _end(lines: list[Text], last: bool) -> None:
    if not last:
        lines.append(Text(""))


_HEADING_STYLES = {
    1: f"bold {FG}",
    2: f"bold {MAGENTA}",
    3: f"bold {CYAN}",
}


def shard_layout(
    block: Block,
    console: Console,
    width: int,
    *,
    first: bool = False,
    last: bool = False,
) -> list[Text]:
    """Soul's block layout with Shard's typography and spacing."""
    lines: list[Text] = []

    if block.kind == "empty":
        return lines

    if block.kind == "heading":
        style = _HEADING_STYLES.get(block.level, f"bold {FG}")
        if block.level == 1:
            lines.extend(
                _centre(_wrap(_styled(block.text, style), console, width), width)
            )
            if not last:
                lines.append(Text(""))
        else:
            if not first:
                lines.append(Text(""))
            lines.extend(_wrap(_styled(block.text, style), console, width))
            if not last:
                lines.append(Text(""))

    elif block.kind == "paragraph":
        lines.extend(_wrap(_styled(block.text, INK), console, width))
        _end(lines, last)

    elif block.kind == "quote":
        body = _wrap(_styled(block.text, f"italic {MUTED}"), console, width - 2)
        lines.extend(_prefix("│ ", line, RULE) for line in body)
        _end(lines, last)

    elif block.kind == "list":
        for position, item in enumerate(block.items, start=1):
            marker = f"{position}. " if block.ordered else "• "
            body = _wrap(_styled(item.text, INK), console, width - len(marker))
            indent = " " * len(marker)
            for line_number, line in enumerate(body):
                lines.append(
                    _prefix(marker if line_number == 0 else indent, line, MUTED)
                )
        _end(lines, last)

    elif block.kind == "code":
        source = block.text.plain.splitlines() or [""]
        for raw in source:
            line = Text("  ")
            line.append(raw, style=INK)
            lines.append(line)
        _end(lines, last)

    elif block.kind == "rule":
        lines.append(Text("─" * min(max(width, 10), 48), style=RULE))
        _end(lines, last)

    return lines


_DEFAULT_TYPE: Directive | None = Directive("type") if SOUL_AVAILABLE else None
_TYPEWRITER_KINDS = frozenset({"heading", "paragraph", "list", "quote", "code"})


def play_document(document: Document, context: RenderContext) -> None:
    """Soul's playback loop, with Shard's block layout instead of Soul's."""
    default_type = _DEFAULT_TYPE
    if default_type is None:
        raise RuntimeError("soul-cli is not installed")
    blocks = document.blocks
    last_visible = max(
        (index for index, block in enumerate(blocks) if block.kind != "empty"),
        default=-1,
    )
    for index, block in enumerate(blocks):
        lines = shard_layout(
            block,
            context.output.console,
            context.output.width,
            first=index == 0,
            last=index == last_visible,
        )
        pauses = [d for d in block.directives if d.name in ("pause", "blink")]
        content = [d for d in block.directives if d.name not in ("pause", "blink")]

        for directive in pauses:
            if directive.name == "blink":
                BlinkEffect().play([], context, directive)
            else:
                PauseEffect().play([], context, directive)

        if content:
            directive = content[-1]
            effect_type = resolve(directive.name)
            if effect_type is None:
                TypeWriterEffect().play(lines, context, default_type)
            else:
                effect_type().play(lines, context, directive)
            continue

        if block.kind in _TYPEWRITER_KINDS:
            TypeWriterEffect().play(lines, context, default_type)
        else:
            context.print_static(lines)


# --------------------------------------------------------------------------
# terminal-shaped output that paints into a Textual widget


class PlaybackCancelled(Exception):
    """Raised inside a playback thread when the reader moves on."""


class CancelledClock:
    def __init__(self, cancelled: threading.Event) -> None:
        self.cancelled = cancelled

    def now(self) -> float:
        return time.perf_counter()

    def sleep(self, seconds: float) -> None:
        if seconds > 0 and self.cancelled.wait(seconds):
            raise PlaybackCancelled()
        if self.cancelled.is_set():
            raise PlaybackCancelled()


def _resolve_style(console: Console, name: str | Style | None) -> Style:
    """Resolve a semantic style, tolerating inline directive markers.

    Soul names an inline tag such as ``soul.fade`` even though no theme entry
    exists for it. Unknown styles stay plain text instead of breaking the frame.
    """
    if name is None:
        return Style()
    if isinstance(name, Style):
        return name
    try:
        return console.get_style(name)
    except Exception:
        return Style()


def _resolve_text(text: Text, console: Console) -> Text:
    """Turn semantic Soul styles into concrete Rich styles for Textual."""
    resolved = Text(text.plain)
    if text.style:
        resolved.style = _resolve_style(console, text.style)
    for span in text.spans:
        style = _resolve_style(console, span.style)
        resolved.spans.append(Span(span.start, span.end, style))
    return resolved


class SoulHost(Protocol):
    """Anything that can own a Soul stage and paint its frames.

    ``ShardApp`` is one; a screen inside another Textual app is another. Its
    running app provides the cross-thread bridge when playback is animated.
    """

    @property
    def generation(self) -> int: ...

    def show_output(
        self, stage: SoulStage, screen: Text, generation: int
    ) -> None: ...


class SoulOutput:
    """A tiny terminal screen: committed lines plus the line being written."""

    def __init__(
        self,
        app: SoulHost,
        stage: SoulStage,
        console: Console,
        generation: int,
    ) -> None:
        self.app = app
        self.stage = stage
        self.console = console
        self.generation = generation
        self.width = console.width
        self.capabilities = Capabilities(
            width=console.width,
            is_tty=True,
            color=True,
            truecolor=True,
            instant=False,
        )
        self.lines: list[Text] = []
        self.current = Text()

    def _screen(self) -> Text:
        screen = Text()
        lines = list(self.lines)
        if self.current.plain or not lines:
            lines.append(self.current)
        for index, line in enumerate(lines):
            if index:
                screen.append("\n")
            screen.append_text(line)
        return _resolve_text(screen, self.console)

    def _push(self) -> None:
        if self.generation != self.app.generation:
            return
        screen = self._screen()
        try:
            if threading.current_thread() is threading.main_thread():
                self.app.show_output(self.stage, screen, self.generation)
                return
            caller = getattr(self.app, "call_from_thread", None)
            if not callable(caller):
                running = getattr(self.app, "app", None)
                caller = getattr(running, "call_from_thread", None)
            if callable(caller):
                caller(self.app.show_output, self.stage, screen, self.generation)
        except Exception:
            # The app can close while a playback thread is still waking up.
            return None

    def _commit(self) -> None:
        self.lines.append(self.current)
        self.current = Text()
        self._push()

    # -- Output protocol

    def write_line(self, text: Text) -> None:
        if self.current.plain:
            self.current.append_text(text)
        else:
            self.current = text.copy()
        self._commit()

    def write_text(self, text: Text) -> None:
        self.current.append_text(text)
        self._push()

    def rewrite_line(self, text: Text, *, erase: bool = True) -> None:
        self.current = text.copy()
        self._push()

    def hide_cursor(self) -> None:
        return None

    def show_cursor(self) -> None:
        return None

    def newline(self) -> None:
        self._commit()

    def reset(self) -> None:
        return None


class SoulStage(Static):
    """The reading column. It receives finished Rich lines from Soul."""

    def show(self, screen: Text, follow: bool = False) -> None:
        self.update(screen)
        if follow:
            follow_output = getattr(self.app, "follow_output", None)
            if callable(follow_output):
                follow_output()

    @property
    def content_width(self) -> int:
        # #slide-body is at most 80 cells wide with 2 cells of padding each side.
        return max(20, min(80, self.app.size.width) - 4)
