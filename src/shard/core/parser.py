from pathlib import Path
from typing import Dict, Union
import yaml

from shard.core.models import Direction, Slide


def parse_slide_content(raw_text: str, fallback_id: str) -> Slide:
    """Parses standard frontmatter + markdown body into a Slide instance."""
    parts = raw_text.strip().split("---", 2)

    if len(parts) >= 3 and not parts[0].strip():
        # Valid frontmatter block enclosed by ---
        yaml_header = parts[1]
        body = parts[2].strip()
        meta = yaml.safe_load(yaml_header) or {}
    else:
        body = raw_text.strip()
        meta = {}

    slide_id = meta.get("id", fallback_id)
    exits: Dict[Direction, str] = {}

    for direction in Direction:
        if direction.value in meta:
            exits[direction] = str(meta[direction.value])

    return Slide(id=slide_id, content=body, exits=exits)


def load_slides_from_directory(dir_path: Union[str, Path]) -> Dict[str, Slide]:
    """Loads all .md files from a given directory graph."""
    path = Path(dir_path)
    slides: Dict[str, Slide] = {}

    for md_file in path.glob("**/*.md"):
        fallback_id = md_file.stem
        content = md_file.read_text(encoding="utf-8")
        slide = parse_slide_content(content, fallback_id=fallback_id)
        slides[slide.id] = slide

    return slides
