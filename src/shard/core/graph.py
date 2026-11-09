from dataclasses import dataclass, field
from typing import Dict, List, Optional

from .models import Direction, Slide


@dataclass
class SlideGraph:
    nodes: Dict[str, Slide] = field(default_factory=dict)
    start_node_id: Optional[str] = None

    def __post_init__(self):
        if self.nodes and not self.start_node_id:
            # Fallback to 'origin' if present, otherwise pick the first loaded node
            self.start_node_id = "origin" if "origin" in self.nodes else next(iter(self.nodes))

    def get_slide(self, slide_id: str) -> Optional[Slide]:
        return self.nodes.get(slide_id)


class Engine:
    def __init__(self, graph: SlideGraph):
        self.graph = graph
        if not graph.start_node_id or graph.start_node_id not in graph.nodes:
            raise ValueError("Graph must contain a valid starting slide ID.")
        
        self.active_id: str = graph.start_node_id
        self.history: List[str] = []

    @property
    def current_slide(self) -> Slide:
        return self.graph.nodes[self.active_id]

    def navigate(self, direction: Direction) -> bool:
        """Attempts to move in the given direction. Returns True if successful."""
        target_id = self.current_slide.get_exit(direction)
        if target_id and target_id in self.graph.nodes:
            self.history.append(self.active_id)
            self.active_id = target_id
            return True
        return False

    def back(self) -> bool:
        """Returns to the previously visited slide if history exists."""
        if self.history:
            self.active_id = self.history.pop()
            return True
        return False
