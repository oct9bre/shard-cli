# Non-Linear Document Engine — Design

## 1. Overview

This project is a terminal-based engine for creating and exploring **non-linear documents**.

Instead of forcing a document into a linear sequence:

```text
Slide 1
   ↓
Slide 2
   ↓
Slide 3
```

the engine allows each piece of content to define where the reader can go:

```text
                 ↑
                 │
             ┌───────┐
             │       │
             │ SLIDE │
             │       │
             └───────┘
            ↙    ↓    ↘
          LEFT DOWN RIGHT
```

The reader explores the document using the four directions:

```text
↑  Up
↓  Down
←  Left
→  Right
```

The engine does **not** know what the content represents.

A document could be:

* a story
* a presentation
* educational material
* documentation
* a personal journal
* a gamebook
* a collection of notes
* an interactive experience

The engine only understands **content and navigation**.

---

# 2. Core Idea

The fundamental abstraction is a **slide**.

A slide contains:

1. Content
2. A set of possible exits

Conceptually:

```text
Slide
├── content
└── exits
    ├── up
    ├── down
    ├── left
    └── right
```

An exit points to another slide.

For example:

```text
present
   │
   ↓
memory
```

means:

```text
present.down = memory
```

The engine does not need to calculate the position of `memory`.

It only needs to know that:

```text
from present
↓
go to memory
```

---

# 3. The Active Slide

At any moment, exactly one slide is the **active slide**.

The active slide is the content currently displayed to the reader.

Example:

```text
Current slide: present
```

The engine renders:

```text
╭──────────────────────────────────────╮
│                                      │
│          I built a new place.        │
│                                      │
│          for my writing...           │
│                                      │
╰──────────────────────────────────────╯
```

The engine then checks the active slide's available exits.

If the slide has:

```text
up
down
right
```

then those are the directions the reader can take.

There is no need for the engine to know about directions that do not exist.

---

# 4. Navigation

Navigation is local.

When the reader chooses a direction, the engine:

1. Reads the current slide.
2. Checks whether that direction has an exit.
3. Moves to the destination slide.
4. Makes the destination slide the new active slide.
5. Reads the new slide's exits.
6. Renders the new slide.

Example:

```text
Current:

        ↑
        │
        ●
        │
   ←────●────→
        │
        ↓
```

The reader chooses:

```text
↓
```

The engine moves:

```text
current → current.down
```

The destination becomes the new current slide.

The engine then checks **that slide's** exits.

---

# 5. Directions Are Not Semantic

The engine must never assign meaning to directions.

For example:

```text
down = memory
up = future
left = past
right = realization
```

is **not part of the engine**.

Those meanings belong entirely to the author.

Another document could use:

```text
down = chapter 2
up = explanation
left = example
right = exercise
```

The engine treats both documents identically.

The only concepts understood by the engine are:

```text
up
down
left
right
```

and destinations.

---

# 6. No Global Coordinate System

The engine does not need to calculate a complete map.

It should not require the author to define:

```text
present = (0, 0)
memory = (0, -1)
raw-truth = (0, -2)
```

The author should not need to think about coordinates.

Instead, relationships are defined locally:

```text
present
  ↓
memory
```

and:

```text
memory
  ↓
raw-truth
```

The engine can navigate the entire structure without ever knowing the global coordinates.

This keeps the document format simple and allows the structure to grow naturally.

---

# 7. Returning to the Previous Slide

When a reader moves from one slide to another, the engine knows where they came from.

Example:

```text
present
   ↓
memory
```

The reader is now at:

```text
memory
```

The engine knows:

```text
previous = present
```

Therefore, the reader can potentially return using:

```text
↑
```

This does not necessarily require the author to define the reverse relationship manually.

The engine may treat the path used to enter a slide as a valid return path.

Example:

```text
present
   ↓
memory
```

becomes:

```text
present ──down──→ memory
present ←─up──── memory
```

The exact implementation of automatic reverse navigation should be decided during implementation, but the core design principle is:

> Navigation should feel natural when moving into and back out of a branch.

---

# 8. Local Exits

A slide may expose any combination of directions.

### Four exits

```text
        ↑
        │
   ←────●────→
        │
        ↓
```

### Three exits

```text
        ↑
        │
        ●────→
        │
        ↓
```

### Two exits

```text
        ↑
        │
        ●────→
```

### One exit

```text
        ↑
        │
        ●
```

### No exits

```text
        ●
```

A slide does not need to have all four directions.

---

# 9. Dead Ends

A slide may intentionally have no outgoing exits.

This creates a dead end in the document.

For example:

```text
present
   ↓
memory
   ↓
truth
```

If `truth` has no exits, the reader has reached the end of that branch.

The engine should handle this gracefully.

Possible UI:

```text
╭────────────────────────────╮
│                            │
│     The end of this path.  │
│                            │
│                            │
╰────────────────────────────╯
```

If the navigation history exists, the reader should still be able to return.

---

# 10. The Document Is a Graph

Internally, the document can be represented as a directed graph.

Example:

```text
             ┌─────────┐
             │ future  │
             └────▲────┘
                  │
                  │
┌──────┐      ┌───┴───┐      ┌─────────────┐
│ past │ ◄─── │present│ ───► │ realization │
└──────┘      └───┬───┘      └─────────────┘
                  │
                  ▼
              ┌────────┐
              │ memory │
              └───┬────┘
                  │
                  ▼
              ┌────────┐
              │  truth │
              └────────┘
```

However, the author does not need to think about graph theory.

The author simply creates content and connects it.

---

# 11. Authoring Philosophy

The format should remain close to normal writing.

The author should be able to write content without thinking about implementation details.

The engine should stay out of the way.

The author should think:

> "What can the reader discover from here?"

rather than:

> "What coordinate should this slide have?"

The document format should therefore avoid unnecessary concepts such as:

```text
x: 0
y: -2
type: memory
category: dream
```

unless those features are explicitly needed later.

---

# 12. Content Is Completely Generic

The engine must not contain hard-coded concepts such as:

```text
memory
dream
story
chapter
future
past
lesson
truth
```

These are ordinary identifiers/content chosen by the author.

For example, one document might create:

```text
past ← present → future
             ↓
           memory
```

while another creates:

```text
variables ← lesson → functions
               ↓
             quiz
```

Both are valid.

The engine does not distinguish between them.

---

# 13. Example Authoring Model

A slide declares its exits in a YAML frontmatter block:

```md
---
id: present
left: birthday
right: realization
down: memory
up: future
---

I built a new place for my writing.
```

Another slide:

```md
---
id: memory
up: present
down: deeper-memory
---

I remember that day.

Seddik nudged my shoulder.

"Safia is sitting behind you."
```

The important part is not the exact syntax.

The important model is:

```text
slide
+
direction → destination
```

The final syntax should be designed around making this model pleasant to write.

---

# 14. Rendering

The terminal renderer should communicate navigation without overwhelming the content.

The main focus remains the current slide.

Example:

```text
╭────────────────────────────────────────────╮
│                                            │
│                08 / 07 / 2026              │
│                                            │
│   So I built a new place.                  │
│                                            │
│   Remember when you asked if you could     │
│   read my writing?                         │
│                                            │
│                                            │
│                    ↑                       │
│                                            │
│              ←     ●     →                │
│                    ↓                       │
│                                            │
╰────────────────────────────────────────────╯
```

Only available directions should be visually enabled.

Unavailable directions should either be hidden or rendered as inactive.

---

# 15. Navigation History

The engine should maintain navigation history.

Example:

```text
present
  ↓
memory
  ↓
dream
```

History:

```text
[present, memory, dream]
```

This allows the reader to return through previously visited locations.

History also opens the possibility of features such as:

* backtracking
* breadcrumbs
* visited-state indicators
* map discovery
* progress tracking

Backtracking, visited-state indicators and the discovered-room map are
implemented in the TUI. Breadcrumbs and progress tracking remain future work.

---

# 16. Future Possibilities

The core system should remain small. Some extensions are now implemented in
the TUI; the rest remain future possibilities:

### Visited nodes (implemented in the TUI)

```text
● visited
○ undiscovered
```

### Mini-map (implemented as the `Tab` map overlay)

```text
      ?
      │
  ●───●───?
      │
      ●
```

The map is derived from exits, so it needs no stored coordinates.

### Links that jump elsewhere

A slide could eventually contain a non-spatial connection to another slide.

### Conditional exits

A direction could become available only after the reader discovers something.

### Locked paths

```text
↓ LOCKED
```

### Interactive content

Slides could eventually contain commands, choices, media, or other terminal interactions.

These should be considered extensions, not requirements for the core engine.

---

# 17. Core Principle

The engine should remain ignorant of the author's meaning.

It should only understand:

```text
CONTENT
   +
NAVIGATION
```

A slide is a place.

A direction is an exit.

Moving through the document changes the active slide.

Everything else belongs to the author.

The engine provides the **
