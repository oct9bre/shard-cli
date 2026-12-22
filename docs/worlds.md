# Writing worlds

Every slide is a Markdown file with YAML frontmatter:

```md
---
id: origin
up: future
down: memory_1
left: past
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

The engine assigns no meaning to directions — `down` could mean "next chapter",
"a memory", or "the next step". That meaning belongs to the author.

## Authoring guide

Read [`../examples/README.md`](../examples/README.md) for a step-by-step guide
that turns a maze drawing into files, using [`../examples/grid`](../examples/grid)
as the worked example. It covers ids, two-way doors, common mistakes, and the
`check` → `graph` → `run` workflow.

## Validation

```bash
shard check examples/demo
```

`check` reports duplicate IDs, dangling exits, unreachable slides, orphan files
(slides no exit references, apart from the start slide), unknown frontmatter
keys and other authoring mistakes. `shard run` runs the same checks before
starting and refuses to open a broken world.

## See the shape of a world

```bash
shard graph examples/demo
```

Prints the exits as a tree from the starting slide, marking cycles, shared
nodes and unreachable slides. The engine never needs this map to navigate — it
is an authoring tool.
