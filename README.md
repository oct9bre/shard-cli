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

<img src="docs/demo.png" alt="Shard showing The Threshold slide in the terminal" width="720">

New to the format? Start with the visual authoring guide in
[`examples/README.md`](examples/README.md) and the 2×2 maze in
[`examples/grid`](examples/grid).

## Install

Requires Python 3.10+ and `git`.

With [pipx](https://pipx.pypa.io/) (recommended for a CLI), including Soul
playback:

```bash
pipx install "shard[soul] @ git+https://github.com/oct9bre/shard-cli.git"
```

Or with pip:

```bash
pip install "shard[soul] @ git+https://github.com/oct9bre/shard-cli.git"
```

Try it without installing, using [uv](https://docs.astral.sh/uv/):

```bash
uvx --from "shard[soul] @ git+https://github.com/oct9bre/shard-cli.git" shard --help
```

Without Soul playback, use `shard` instead of `shard[soul]`. Shard alone still
runs: slides are printed as plain Markdown and `:::` directives do not animate.

From a checkout for development:

```bash
git clone https://github.com/oct9bre/shard-cli.git
cd shard-cli
python3 -m venv .venv
. .venv/bin/activate
pip install -e ".[soul,dev]"   # or ".[dev]" for plain Markdown only
```

Verify:

```bash
shard --help
```

To try the bundled example worlds from a checkout:

```bash
shard check examples/demo
shard run examples/demo
```

Or run without installing at all:

```bash
PYTHONPATH=src python3 -m shard run examples/grid
```

## Explore a world

```bash
shard run examples/demo
```

`examples/demo` is a small demonstration world built to exercise every
feature: four exits, loops, dead ends, a long scrollable slide, visited
markers and restart. For the smallest possible maze, try:

```bash
shard run examples/grid
```

| Key | Action |
| --- | --- |
| `↑ ↓ ← →` or `h j k l` | Move through the writing |
| `b` / `Backspace` | Return to the previous slide |
| `PageUp` / `PageDown` | Scroll a long slide |
| `Tab` | Open the map of discovered rooms |
| `space` | Skip Soul playback |
| `s` | Replay this slide |
| `r` | Restart at the beginning |
| `?` | Show help |
| `q` | Quit |

## Map

Press `Tab` to open the map of discovered rooms. Shard places each room by
following exits from the starting slide and only connects rooms whose
direction matches a declared exit — no coordinates are stored in Markdown.

<img src="docs/map.png" alt="Shard's map overlay showing the discovered demo world" width="720">

## Soul playback

Soul playback is included in the `soul` extra described under
[Install](#install). When `soul-cli` is importable, Shard plays each slide
through Soul instead of printing it fully formed. Text arrives with Soul's
default typewriter, and `:::` directives add pacing and atmosphere:

```md
::: fade duration=1.4
The path ends in white dust.
:::
```

`examples/demo` uses `fade`, `echo`, `reveal` and `sweep`. A visited room
renders instantly; `space` skips the current playback and `s` replays it.
Pass `--no-soul` to `shard run` to keep the plain Markdown body, and Shard
falls back to that body automatically when `soul-cli` is not installed.

## Validate a world

```bash
shard check examples/demo
```

`check` reports duplicate IDs, dangling exits, unreachable slides, orphan
files (slides no exit references, apart from the start slide), unknown
frontmatter keys and other authoring mistakes. `shard run` runs the same
checks before starting and refuses to open a broken world.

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

A door is one-way in the file that declares it. For a two-way door between
`origin` and `memory_1`, write `down: memory_1` in `origin.md` **and**
`up: origin` in `memory_1.md`. The `b` key always goes back through history,
but arrows only appear where an exit is declared.

**New to writing worlds?** Read [`examples/README.md`](examples/README.md) — a
step-by-step guide that turns a maze drawing into files, using
[`examples/grid`](examples/grid) as the worked example. It covers ids, two-way
doors, common mistakes, and the `check` → `graph` → `run` workflow.

The engine assigns no meaning to directions — `down` could mean "next chapter",
"a memory", or "the next step". That meaning belongs to the author.

## Status

Shard is at **0.1.0**. See [CHANGELOG.md](CHANGELOG.md) for user-visible
changes.

See [`VISION.md`](VISION.md) and [`DESIGN.md`](DESIGN.md) for the full design.

## License

MIT — see [LICENSE](LICENSE).
