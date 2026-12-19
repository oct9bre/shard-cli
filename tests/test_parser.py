from pathlib import Path

from shard.core.models import Direction, Severity
from shard.core.parser import load_world, parse_slide, split_frontmatter

WORLD = """\
---
id: origin
down: memory_1
right: realization
---

# Origin

Hello.
"""


def test_split_frontmatter_valid():
    header, body = split_frontmatter(WORLD)
    assert "id: origin" in header
    assert body.startswith("# Origin")


def test_split_frontmatter_missing():
    assert split_frontmatter("# Just a note\n") is None


def test_split_frontmatter_horizontal_rule_in_body():
    raw = "---\nid: a\n---\n\n# A\n\n---\n\nafter\n"
    header, body = split_frontmatter(raw)
    assert "id: a" in header
    assert body.endswith("after")


def test_parse_slide_exits_and_content():
    slide, issues = parse_slide(WORLD, fallback_id="file")
    assert slide is not None
    assert slide.id == "origin"
    assert slide.exits == {
        Direction.DOWN: "memory_1",
        Direction.RIGHT: "realization",
    }
    assert "# Origin" in slide.content
    assert not issues


def test_parse_slide_without_frontmatter_is_skipped():
    slide, issues = parse_slide("# nope\n", fallback_id="nope", source="nope.md")
    assert slide is None
    assert any(issue.code == "no-frontmatter" for issue in issues)


def test_parse_slide_warns_on_unknown_key():
    raw = "---\nid: a\ndowm: b\n---\n\ncontent\n"
    slide, issues = parse_slide(raw, fallback_id="a")
    assert slide is not None
    assert any(issue.code == "unknown-key" for issue in issues)


def test_parse_slide_rejects_empty_id():
    raw = "---\nid: ''\n---\n\ncontent\n"
    slide, issues = parse_slide(raw, fallback_id="a")
    assert slide is None
    assert any(issue.code == "bad-id" and issue.severity == Severity.ERROR for issue in issues)


def test_parse_slide_rejects_invalid_yaml():
    raw = "---\nid: [unclosed\n---\n\ncontent\n"
    slide, issues = parse_slide(raw, fallback_id="a")
    assert slide is None
    assert any(issue.code == "bad-yaml" for issue in issues)


def test_load_world_duplicate_ids(tmp_path: Path):
    (tmp_path / "a.md").write_text("---\nid: same\n---\n\nA\n", encoding="utf-8")
    (tmp_path / "b.md").write_text("---\nid: same\n---\n\nB\n", encoding="utf-8")

    result = load_world(tmp_path)

    assert list(result.slides) == ["same"]
    assert result.slides["same"].content == "A"
    assert any(issue.code == "duplicate-id" for issue in result.errors)


def test_load_world_ignores_readme_and_hidden_dirs(tmp_path: Path):
    (tmp_path / "origin.md").write_text("---\nid: origin\n---\n\nStart\n", encoding="utf-8")
    (tmp_path / "README.md").write_text("# About this world\n", encoding="utf-8")
    hidden = tmp_path / ".drafts"
    hidden.mkdir()
    (hidden / "old.md").write_text("---\nid: old\n---\n\nOld\n", encoding="utf-8")

    result = load_world(tmp_path)

    assert set(result.slides) == {"origin"}


def test_load_world_missing_directory(tmp_path: Path):
    result = load_world(tmp_path / "nope")
    assert result.slides == {}
    assert any(issue.code == "bad-path" for issue in result.errors)


def test_load_world_empty_directory_is_an_error(tmp_path: Path):
    result = load_world(tmp_path)
    assert result.slides == {}
    assert any(
        issue.code == "no-files" and issue.severity == Severity.ERROR
        for issue in result.errors
    )
