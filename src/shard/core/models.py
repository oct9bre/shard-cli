from dataclasses import dataclass, field
from enum import Enum


class Direction(str, Enum):
    UP = "up"
    DOWN = "down"
    LEFT = "left"
    RIGHT = "right"


class Severity(str, Enum):
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


@dataclass(frozen=True)
class Issue:
    """A single authoring problem found while loading or validating a world."""

    severity: Severity
    code: str
    message: str
    source: str | None = None

    def __str__(self) -> str:
        location = f" ({self.source})" if self.source else ""
        return f"{self.severity.value}: {self.message}{location}"


@dataclass(frozen=True)
class Slide:
    id: str
    content: str
    exits: dict[Direction, str] = field(default_factory=dict)

    def get_exit(self, direction: Direction) -> str | None:
        return self.exits.get(direction)
