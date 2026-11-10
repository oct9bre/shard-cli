import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Union

import yaml

from shard.core.models import Direction, Issue, Severity, Slide

# A leading YAML frontmatter block: --- ... --- at the very start of the file.
# The header is optional so an empty block (---\n---) is still valid.
FRONTMATTER_RE = re.compile(
    r"\A---[ \t]*\n(?:(?P<header>.*?)\n)?---[ \t]*(?:\n|\Z)",
    re.DOTALL,
)

EXIT_KEYS = {direction.value for direction in Direction}

IGNORED_DIRS = {
    ".git",
    ".hg",
    ".svn",
    "__pycache__",
    "node_modules",
    ".venv",
    "venv",
    ".idea",
    ".vscode",
}

# Docs that commonly live next to a world but are not part of it.
IGNORED_FILES = {
    "readme.md",
    "changelog.md",
    "contributing.md",
    "code_of_conduct.md",
    "license",
    "license.md",
}


@dataclass
class LoadResult:
    """Slides loaded from a directory, plus every problem found on the way."""

    slides: Dict[str, Slide] = field(default_factory=dict)
    issues: List[Issue] = field(default_factory=list)

    @property
    def errors(self) -> List[Issue]:
        return [issue for issue in self.issues if issue.severity == Severity.ERROR]

    @property
    def warnings(self) -> List[Issue]:
        return [issue for issue in self.issues if issue.severity == Severity.WARNING]

    @property
    def ok(self) -> bool:
        return not self.errors


def split_frontmatter(raw_text: str) -> Optional[Tuple[str, str]]:
    """Split a file into (yaml_header, body), or None when it has no frontmatter."""
    normalized = raw_text.replace("\r\n", "\n").replace("\r", "\n")
    match = FRONTMATTER_RE.match(normalized)
    if match is None:
        return None
    header = match.group("header") or ""
    body = normalized[match.end() :].strip()
    return header, body


def parse_slide(
    raw_text: str,
    fallback_id: str,
    source: Optional[str] = None,
) -> Tuple[Optional[Slide], List[Issue]]:
    """Parse one Markdown file into a Slide, reporting any problems found."""
    issues: List[Issue] = []
    split = split_frontmatter(raw_text)

    if split is None:
        issues.append(
            Issue(
                Severity.WARNING,
                "no-frontmatter",
                "skipped: file has no YAML frontmatter block",
                source,
            )
        )
        return None, issues

    header, body = split

    try:
        meta = yaml.safe_load(header) or {}
    except yaml.YAMLError as exc:
        issues.append(
            Issue(Severity.ERROR, "bad-yaml", f"invalid YAML frontmatter: {exc}", source)
        )
        return None, issues

    if not isinstance(meta, dict):
        issues.append(
            Issue(
                Severity.ERROR,
                "bad-frontmatter",
                "frontmatter must be a mapping of keys to values",
                source,
            )
        )
        return None, issues

    meta = {str(key): value for key, value in meta.items()}

    slide_id = meta.get("id", fallback_id)
    if not isinstance(slide_id, str) or not slide_id.strip():
        issues.append(
            Issue(
                Severity.ERROR,
                "bad-id",
                "slide id must be a non-empty string",
                source,
            )
        )
        return None, issues
    slide_id = slide_id.strip()

    exits: Dict[Direction, str] = {}
    for direction in Direction:
        value = meta.get(direction.value)
        if value is None:
            continue
        if isinstance(value, bool) or not isinstance(value, (str, int)):
            issues.append(
                Issue(
                    Severity.ERROR,
                    "bad-exit",
                    f"{direction.value} exit must be a slide id (string)",
                    source,
                )
            )
            continue
        target = str(value).strip()
        if not target:
            issues.append(
                Issue(
                    Severity.WARNING,
                    "empty-exit",
                    f"ignoring empty {direction.value} exit",
                    source,
                )
            )
            continue
        exits[direction] = target

    for key in sorted(set(meta) - {"id"} - EXIT_KEYS):
        issues.append(
            Issue(
                Severity.WARNING,
                "unknown-key",
                f"unknown frontmatter key '{key}' (known keys: id, up, down, left, right)",
                source,
            )
        )

    if not body:
        issues.append(
            Issue(Severity.WARNING, "empty-slide", "slide has no content", source)
        )

    return Slide(id=slide_id, content=body, exits=exits), issues


def parse_slide_content(raw_text: str, fallback_id: str) -> Optional[Slide]:
    """Compatibility helper: parse a slide and drop any reported issues."""
    slide, _ = parse_slide(raw_text, fallback_id)
    return slide


def load_world(dir_path: Union[str, Path]) -> LoadResult:
    """Load every slide in a directory tree, collecting issues as we go."""
    root = Path(dir_path)
    result = LoadResult()

    if not root.exists() or not root.is_dir():
        result.issues.append(
            Issue(Severity.ERROR, "bad-path", f"'{root}' is not a directory")
        )
        return result

    files = [
        path
        for path in sorted(root.rglob("*.md"), key=lambda path: str(path).lower())
        if not _should_skip(path, root)
    ]

    if not files:
        result.issues.append(
            Issue(Severity.WARNING, "no-files", f"no .md files found in '{root}'")
        )
        return result

    sources: Dict[str, str] = {}

    for md_file in files:
        relative = str(md_file.relative_to(root))
        try:
            raw_text = md_file.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError) as exc:
            result.issues.append(
                Issue(Severity.ERROR, "read-failed", f"could not read file: {exc}", relative)
            )
            continue

        slide, issues = parse_slide(raw_text, fallback_id=md_file.stem, source=relative)
        result.issues.extend(issues)

        if slide is None:
            continue

        if slide.id in result.slides:
            first_source = sources.get(slide.id)
            origin = f" (first defined in {first_source})" if first_source else ""
            result.issues.append(
                Issue(
                    Severity.ERROR,
                    "duplicate-id",
                    f"duplicate slide id '{slide.id}'{origin}; keeping the first definition",
                    relative,
                )
            )
            continue

        result.slides[slide.id] = slide
        sources[slide.id] = relative

    if not result.slides:
        result.issues.append(
            Issue(Severity.ERROR, "no-slides", f"no slides could be loaded from '{root}'")
        )

    return result


def load_slides_from_directory(dir_path: Union[str, Path]) -> Dict[str, Slide]:
    """Compatibility helper: load slides and drop any reported issues."""
    return load_world(dir_path).slides


def _should_skip(path: Path, root: Path) -> bool:
    try:
        parts = path.relative_to(root).parts
    except ValueError:
        parts = path.parts

    if any(
        part in IGNORED_DIRS or part.startswith(".")
        for part in parts[:-1]
    ):
        return True

    name = path.name.lower()
    if name.startswith("."):
        return True

    return name in IGNORED_FILES
