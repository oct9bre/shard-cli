# Writing a Shard world

A beginner's guide to turning a maze drawing into Markdown files.

If connections feel confusing, start with the tiny **2×2 grid** in
`examples/grid/` and copy its pattern. It is the smallest complete maze: four
rooms, four two-way doors, nothing else.

Commands in this guide assume you are in the repository root. Replace
`examples/grid` with the path to your own world when you create one.

---

## 1. The whole idea

- **One `.md` file = one room.**
- The block at the top of the file, between the `---` lines, lists the doors.
- A door is written as `direction: id_of_another_room`.
- The engine follows ids. It never needs coordinates or a global map.

An empty room with no doors:

```md
---
id: origin
---

# Origin

Nothing here yet.
```

A room with one door leading down to a room called `memory`:

```md
---
id: origin
down: memory
---

# Origin

There is a memory below this room.
```

The only four directions are `up`, `down`, `left` and `right`.

---

## 2. Your first connection: a pair of rooms

Create two files.

**`origin.md`**

```md
---
id: origin
down: memory
---

# Origin

The memory is below.
```

**`memory.md`**

```md
---
id: memory
up: origin
---

# Memory

The origin is above.
```

Run:

```bash
shard run .
```

`origin` is the starting room. Press `↓` and you arrive in `memory`.
Press `↑` and you go back.

### The important part

Doors are **one-way declarations**.

- `down: memory` in `origin.md` creates the down door **from origin**.
- `up: origin` in `memory.md` creates the up door **from memory**.

If you only write the first line, the reader still has the down arrow, but
there is no up arrow in `memory`. The `b` key always goes back through history,
but declared arrows are not automatic. **If you want a two-way door, write both
sides.**

---

## 3. The four keys

| Key | Door | Example |
| --- | --- | --- |
| `up` | room above | `up: library` |
| `down` | room below | `down: cellar` |
| `left` | room to the left | `left: garden` |
| `right` | room to the right | `right: kitchen` |

That is the entire format. Everything else is Markdown prose.

YAML formatting rules:

- The first line of the file must be `---`.
- The frontmatter ends with another `---` line.
- Use `key: value`, one per line. Simple ids do not need quotes.
- Do not use tabs.
- A line starting with `#` inside the frontmatter is a comment and is ignored.

```md
---
id: origin
# up: future
# left: past
down: memory
---
```

Only `id` and `down` count here. The commented lines are notes for you.

---

## 4. How ids work

The `id` is the name other files use to point at this room.

```md
---
id: memory_1
---
```

- If you omit `id`, the filename without `.md` is used. `memory_1.md` becomes
  `memory_1`.
- The easiest habit: **make the id and the filename match exactly.**
- Use lowercase letters, numbers and underscores: `memory_1`, `day_two`,
  `chapter_03`. Avoid spaces.
- Every id must be unique.
- Files may live in subfolders; the loader searches recursively. A flat folder
  is easiest while you are learning.

No id needs to be the filename, but when they differ you have to remember two
names. Matching them removes that problem completely.

---

## 5. The easy method: draw first, type second

The connection setup becomes easy if you never type a door you have not already
drawn.

### Step 1 — Draw the rooms in a grid

Boxes only. No coordinates to type, just a drawing for yourself.

```text
library ──→ study
   ↑           ↑
   │           │
origin  ──→ kitchen
```

The arrows mean:

- `origin` has a door **up** to `library` and a door **right** to `kitchen`.
- `library` has a door **right** to `study`.
- `kitchen` has a door **up** to `study`.

### Step 2 — Name every box

Names become ids:

```text
origin, library, kitchen, study
```

### Step 3 — For every box, say the doors out loud

> "From the origin, up is the library, right is the kitchen."

> "From the library, down is the origin, right is the study."

> "From the kitchen, left is the origin, up is the study."

> "From the study, left is the library, down is the kitchen."

### Step 4 — Turn each sentence into one file

Only write the directions that have a door. Nothing else.

**`origin.md`**

```md
---
id: origin
up: library
right: kitchen
---
```

**`library.md`**

```md
---
id: library
down: origin
right: study
---
```

**`kitchen.md`**

```md
---
id: kitchen
left: origin
up: study
---
```

**`study.md`**

```md
---
id: study
left: library
down: kitchen
---
```

Add whatever prose you like below the frontmatter.

### Step 5 — Check and look at the shape

```bash
shard check examples/grid
shard graph examples/grid
```

`shard check` tells you if any door points at a room that does not exist.
`shard graph` prints the connections so you can compare them with your drawing.

Then run it:

```bash
shard run examples/grid
```

That is the whole method. Drawing → names → one sentence per room → frontmatter.

---

## 6. The sentence trick

Whenever you are unsure what to type, complete this sentence:

> "From **room A**, **direction** is **room B**."

Then write exactly:

```yaml
direction: room B
```

Examples:

| Sentence | Line to type |
| --- | --- |
| From the origin, up is the library. | `up: library` |
| From the study, left is the library. | `left: library` |
| From the garden, down is the pond. | `down: pond` |

If you cannot say it, do not type it.

---

## 7. Two-way doors

A two-way door needs two lines in two different files.

```text
   origin
      ↕
   memory
```

**origin.md**

```md
---
id: origin
down: memory
---
```

**memory.md**

```md
---
id: memory
up: origin
---
```

The direction reverses on the other side: `down` one way becomes `up` the other.
`left` becomes `right`, and so on.

There is **no automatic reverse arrow**. `b` always walks back through your
history, but the HUD only shows exits that are declared in the file.

---

## 8. Loops and dead ends are allowed

A loop:

```md
---
id: corridor
left: echo
---
```

```md
---
id: echo
right: corridor
---
```

A dead end is simply a room with no exit lines:

```md
---
id: ending
---

# Ending

There is nowhere else to go from here.
```

Dead ends are reported as notes by `shard check` — they are allowed and often
meaningful. An **unreachable** room is different: it exists, but no door leads
to it. `shard check` reports that as a warning.

---

## 9. Common mistakes

| What you see | What it means | How to fix it |
| --- | --- | --- |
| `dangling-exit` | A door points to an id that does not exist. | Fix the spelling, or create the missing file. |
| `missing-start` | There is no `origin` slide, or `--start` names a missing id. | Add an `id: origin` file, or pass `--start <id>`. |
| `duplicate-id` | Two files use the same id. | Rename one id. Keep filename and id matched. |
| `unknown-key` | A frontmatter key is misspelled, such as `dowm` or `rigth`. | Use only `id`, `up`, `down`, `left`, `right`. |
| `no-frontmatter` | A `.md` file has no `---` block, so it is skipped. | Add frontmatter, or ignore the warning if it is a note. |
| `unreachable` | No door leads to this room. | Add a door from a room that can be reached. |
| `dead-end` | This room has no exits. | This is allowed. Add an exit only if you want one. |
| A door does nothing | The exit points at a missing id, or you forgot the reverse door. | Run `shard check` and `shard graph`. |

A door that silently does nothing is almost always a typo. `shard check` exists
to catch exactly that.

---

## 10. Check your work

```bash
shard new my-story          # create a starter world
shard check my-story        # find broken ids and typo keys
shard graph my-story        # see the maze as a tree
shard run my-story          # explore it
```

Recommended loop:

1. Add one room.
2. Add its doors.
3. Run `shard check`.
4. Run `shard graph` and compare with your drawing.
5. Run `shard run` and walk through it.

Do not wait until the end. One room at a time is much easier.

---

## 11. Copy-paste templates

### A room with all four doors

```md
---
id: crossroads
up: sky
down: cellar
left: past
right: future
---

# Crossroads

Every direction is open.
```

### A room with one door

```md
---
id: hallway
down: next_room
---

# Hallway

One way forward.
```

### A dead end

```md
---
id: ending
---

# Ending

No exits.
```

### A two-way link between A and B

In `a.md`:

```md
---
id: a
down: b
---
```

In `b.md`:

```md
---
id: b
up: a
---
```

---

## 12. Learn from complete worlds

| Example | What it teaches |
| --- | --- |
| `examples/grid` | The smallest complete 2×2 maze, with two-way doors. Start here. |
| `examples/demo` | Every feature: four exits, loops, dead ends, a long scrollable slide. |
| `examples/gk` | A small story-shaped world. |
| `examples/story` | A minimal two-slide world. |

Run any of them directly:

```bash
shard run examples/grid
shard run examples/demo
shard graph examples/demo
```

---

## 13. One-line cheat sheet

> One file per room. `id:` names the room. `up/down/left/right:` name the
> rooms through each door. Two-way doors need one line in each file.

If you remember only that, you can build any maze.
