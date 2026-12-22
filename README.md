# Shard

A terminal engine for non-linear, explorable documents.

Shard turns a folder of Markdown files into a world of rooms. Each file is a
place; its frontmatter declares exits up, down, left and right to other files.
The reader moves through the writing instead of scrolling past it.

```text
        future
          ↑
past ←  HERE  → realization
          ↓
        memory
```

![Shard showing The Threshold slide in the terminal](docs/demo.png)

## Install

Requires Python 3.10+ and `git`.

With [pipx](https://pipx.pypa.io/) (recommended for a CLI), including optional
Soul playback:

```bash
pipx install "shard[soul] @ git+https://github.com/oct9bre/shard-cli.git"
```

For plain Markdown without Soul playback:

```bash
pipx install git+https://github.com/oct9bre/shard-cli.git
```

Try it without installing, using [uv](https://docs.astral.sh/uv/):

```bash
uvx --from "shard[soul] @ git+https://github.com/oct9bre/shard-cli.git" shard --help
```

## Quick start

```bash
shard new my-story       # two linked starter slides
shard check my-story     # validate ids, exits and reachability
shard run my-story       # walk the world
```

The repository includes a small demonstration world and the smallest complete
maze:

```bash
git clone https://github.com/oct9bre/shard-cli.git
cd shard-cli
shard run examples/demo
shard run examples/grid
```

New to the format? The visual guide in
[`examples/README.md`](examples/README.md) turns a maze drawing into Markdown
files, using `examples/grid` as the worked example.

## Writing a world

Every slide is a Markdown file with YAML frontmatter. The known keys are `id`,
`up`, `down`, `left` and `right`; each exit names another slide's `id`.

```md
---
id: origin
down: memory_1
right: realization
---

# 08/07/2026

So I built a new place.
```

No coordinates or global map are stored. `shard check` validates the world,
`shard graph` prints its exits as a tree from the starting slide, and `shard
run` opens the reader. Directions carry no built-in meaning — `down` could be
"next chapter", "a memory", or "the next step".

## Moving around

| Key | Action |
| --- | --- |
| `↑ ↓ ← →` or `h j k l` | Move through the writing |
| `b` / `Backspace` | Return to the previous slide |
| `PageUp` / `PageDown` | Scroll a long slide |
| `Tab` | Open the map of discovered rooms |
| `space` / `s` | Skip or replay Soul playback |
| `r` | Restart at the beginning |
| `?` | Help |
| `q` | Quit |

When `soul-cli` is installed, slides are animated with Soul instead of printed
fully formed; `:::` directives add pacing and atmosphere. Without Soul, or with
`--no-soul`, slides print as plain Markdown.

## More

- [Writing worlds](docs/worlds.md) — frontmatter, doors, ids and validation
- [Playback and map](docs/playback.md) — keys, map, Soul directives and effects
- [Commands](docs/commands.md) — `run`, `check`, `graph`, `new`
- [Authoring guide](examples/README.md) — the step-by-step tutorial
- [`VISION.md`](VISION.md), [`DESIGN.md`](DESIGN.md), [`CHANGELOG.md`](CHANGELOG.md)

## Development

```bash
git clone https://github.com/oct9bre/shard-cli.git
cd shard-cli
python3 -m venv .venv
. .venv/bin/activate
pip install -e ".[soul,dev]"   # or ".[dev]" for plain Markdown only
python -m pytest
mypy
ruff check src tests
```

Or run without installing at all:

```bash
PYTHONPATH=src python3 -m shard run examples/grid
```

## License

MIT
