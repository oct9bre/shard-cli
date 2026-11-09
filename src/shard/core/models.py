from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Optional


class Direction(str, Enum):
    UP = "up"
    DOWN = "down"
    LEFT = "left"
    RIGHT = "right"


@dataclass(frozen=True)
class Slide:
    id: str
    content: str
    exits: Dict[Direction, str] = field(default_factory=dict)

    def get_exit(self, direction: Direction) -> Optional[str]:
        return self.exits.get(direction)
