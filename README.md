# Shard

> **Shard — pieces of a wandering mind.**

Shard turns a folder of Markdown files into an **explorable document**. Each
file is a place; each place can have exits up, down, left and right. The reader
moves through the writing instead of scrolling past it.

```text
        future
          ↑
past ←  HERE  → realization
          ↓
        memory
```

## Install

```bash
git clone <repo> shard-cli
cd shard-cli
pip install -e .
```

Or run it without installing:

```bash
PYTHONPATH=src python -m shard.cli run examples/gk
```

## Explore a world

```bash
shard run examples/demo
```

`examples/demo` is a small demonstration world built to exercise every
feature: four exits, loops, dead ends, a long scrollable slide, visited
markers and restart.

| Key | Action |
| --- | --- |
| `↑ ↓ ← →` or `h j k l` | Move through the writing |
| `b` / `Backspace` | Return to the previous slide |
| `PageUp` / `PageDown` | Scroll a long slide |
| `Tab` | Open the map of discovered rooms |
| `r` | Restart at the beginning |
| `?` | Show help |
| `q` | Quit |

## Validate a world

```bash
shard check examples/gk
```

`check` reports duplicate IDs, dangling exits, unreachable slides, unknown
frontmatter keys and other authoring mistakes. `shard run` runs the same checks
before starting and refuses to open a broken world.

## See the shape of a world

```bash
shard graph examples/demo
```

Prints the exits as a tree from the starting slide, marking cycles, shared
nodes and unreachable slides. The engine never needs this map to navigate —
it is an authoring tool.

## Start a new world

```bash
shard new my-story
shard run my-story
```

Creates a directory with two linked starter slides and a commented frontmatter
template. Use `--force` to write into a non-empty directory.

## Writing a world

Every slide is a Markdown file with YAML frontmatter:

```md
---
id: origin
down: memory_1
right: realization
---

# 08/07/2026

So I built a new place.
```

The known keys are `id`, `up`, `down`, `left` and `right`. An exit value is the
`id` of another slide. Slides without exits are dead ends, which is allowed.

The engine assigns no meaning to directions — `down` could mean "next chapter",
"a memory", or "the next step". That meaning belongs to the author.

See [`VISION.md`](VISION.md) and [`DESIGN.md`](DESIGN.md) for the full design.
