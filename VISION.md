# Vision

## What This Engine Is

This engine turns a collection of Markdown slides into an **explorable document**.

The author writes normally.

The engine provides the space.

Instead of reading:

```text
slide 1
↓
slide 2
↓
slide 3
↓
slide 4
```

the reader explores:

```text
        slide
          ↑
slide ← HERE → slide
          ↓
        slide
```

The reader is not following a fixed sequence.

They are moving through the author's writing.

---

# The Real Use Case

Imagine I want to write about an old friend.

Normally, I might create:

```text
story.md
journal.md
memories.md
dreams.md
notes.md
```

And then the reader has to scroll through everything.

But my thoughts don't actually work like that.

One paragraph reminds me of something.

That memory reminds me of another memory.

That memory leads to a realization.

A realization makes me remember something from the present.

The writing is naturally non-linear.

So instead, I create a world.

---

# Writing the World

My project could look like this:

```text
my-story/
├── story.md
├── slides/
│   ├── origin.md
│   ├── present.md
│   ├── memory_1.md
│   ├── memory_2.md
│   ├── realization.md
│   └── ending.md
└── assets/
```

Each Markdown file is a place.

For example:

```md
---
id: origin
down: memory_1
right: day_2
---

# 08/07/2026

So I built a new place.

Remember when you asked if you could read my writing?

This is where it lives now.
```

Another:

```md
---
id: memory_1
up: origin
down: deep_realization
---

# Memory Shard: Password

I forgot my account's password...

Tried mine, tried yours...

oh right, adding 's' to the end.
```

Another:

```md
---
id: deep_realization
up: memory_1
right: present
---

There was something strange
about remembering that password.

I hadn't thought about it in months.

But apparently some part of me
still remembered.
```

The author doesn't need to describe what these slides *are*.

There is no:

```yaml
type: memory
```

There is no:

```yaml
type: dream
```

There is no:

```yaml
position:
  x: 4
  y: 7
```

The author only defines the writing and where the reader can go.

---

# Starting the Engine

The author runs:

```bash
shard run story/
```

The engine loads the document.

The first slide becomes the active slide.

The terminal becomes the world.

---

# What the Reader Sees

The reader might see something like:

```text
┌──────────────────────────────────────────────────────────────┐
│                                                              │
│  # 08/07/2026                                                │
│                                                              │
│  So I built a new place.                                     │
│                                                              │
│  Remember when you asked if you could read my writing?       │
│  This is where it lives now.                                │
│                                                              │
│                                                              │
│                                                              │
│                         ↑                                    │
│                         │                                    │
│                    [ future ]                                 │
│                                                              │
│        [ past ]  ←  YOU ARE HERE  →  [ realization ]        │
│                                                              │
│                         │                                    │
│                         ↓                                    │
│                     [ memory ]                                │
│                                                              │
└──────────────────────────────────────────────────────────────┘

↑ ↓ ← →  Explore
q         Quit
```

The exact UI is not important.

The important part is the feeling:

**I am somewhere inside the writing.**

---

# Moving Through It

The reader presses:

```text
↓
```

The current slide disappears and `memory_1` becomes active.

Now the terminal shows:

```text
┌──────────────────────────────────────────────────────────────┐
│                                                              │
│  # Memory Shard: Password                                    │
│                                                              │
│  I forgot my account's password...                           │
│                                                              │
│  Tried mine, tried yours...                                  │
│                                                              │
│  oh right, adding 's' to the end.                            │
│                                                              │
│                                                              │
│                         ↑                                    │
│                         │                                    │
│                      [origin]                                │
│                                                              │
│                         │                                    │
│                         ↓                                    │
│                 [deep realization]                           │
│                                                              │
└──────────────────────────────────────────────────────────────┘
```

The available directions changed.

The engine didn't calculate a new global map.

It simply asked:

> "What exits does `memory_1` have?"

The answer was:

```text
up   → origin
down → deep_realization
```

---

# The Reader Can Get Lost

And this is the important part.

The reader doesn't necessarily know where the writing will take them.

They might go:

```text
origin
  ↓
memory_1
  ↓
deep_realization
  →
present
  ↑
future
  ←
another memory
```

Another reader might take a completely different route.

```text
origin
  →
day_2
  →
conversation
  ↓
dream
  ↓
ending
```

Both readers explored the same document.

But they experienced it differently.

---

# It Can Loop

Nothing prevents the author from creating loops.

For example:

```text
present
   ↓
memory
   ↓
realization
   ↑
present
```

The reader can return to `present`.

The world doesn't have to behave like a traditional book.

---

# It Can Have Dead Ends

A slide can have no exits:

```md
---
id: ending
---

And that's where the memory ends.

I never found out what happened after that.
```

When the reader reaches it:

```text
┌──────────────────────────────────────────────────────────────┐
│                                                              │
│  And that's where the memory ends.                           │
│                                                              │
│  I never found out what happened after that.                 │
│                                                              │
│                                                              │
│                                                              │
│                     No exits.                                │
│                                                              │
│                     [ q ] quit                               │
│                                                              │
└──────────────────────────────────────────────────────────────┘
```

The lack of an exit is itself meaningful.

---

# The Same Engine Can Be Used for Other Things

The engine doesn't know that my slides are about friendship.

The exact same system could be used for a completely different document.

## A Presentation

```text
Introduction
   ↓
Problem
   ↓
Solution
  ↙ ↘
Data  Architecture
   ↓
Conclusion
```

Instead of pressing "Next" through a presentation, the audience explores it.

---

## Educational Material

A lesson could look like:

```text
       Advanced
          ↑
Basics ← Algebra → Geometry
          ↓
       Exercises
```

A student can move toward whatever they want to study.

---

## Documentation

Imagine documentation for a large project:

```text
              Deployment
                   ↑
Installation ← Project → Configuration
                   ↓
                 Usage
                   ↓
               Examples
```

The documentation becomes a navigable space.

---

## A Journal

A personal journal could be structured like:

```text
              Future
                ↑
Past ← Present → Thoughts
                ↓
             Memories
                ↓
              Dreams
```

But the engine doesn't know those are "past", "future", "thoughts", or "dreams."

They're simply slides.

The author gives them meaning.

---

# The Engine's Perspective

The author sees:

```text
Markdown files
       ↓
frontmatter
       ↓
exits
       ↓
content
```

The engine sees:

```text
        ┌──────────────┐
        │    origin    │
        └──────┬───────┘
               │ down
               ↓
        ┌──────────────┐
        │   memory_1   │
        └──────┬───────┘
               │ down
               ↓
        ┌──────────────┐
        │ realization  │
        └──────────────┘
```

The reader sees:

```text
A world.
```

The author sees:

```text
My writing.
```

The engine sees:

```text
Content + exits.
```

That separation is the core of the project.

---

# The Experience I Want

I don't want this to feel like:

> "I'm reading a Markdown file."

I want it to feel like:

> "I'm exploring someone's thoughts."

Or:

> "I'm walking through a story."

Or:

> "I'm navigating a document."

The terminal becomes the interface between the reader and the writing.

There is no traditional page number.

There doesn't necessarily have to be a scrollbar.

There doesn't have to be a `Next` button.

There is simply:

```text
                 Where am I?
                      ↓
                  This slide
                 ↙    ↓    ↘
              exits  exits  exits
                      ↓
                Where can I go?
```

---

# The First Real Version

The first version doesn't need to be complicated.

It only needs to do this:

```text
1. Load Markdown slides.
2. Find the starting slide.
3. Render its content.
4. Read its four exits.
5. Wait for arrow-key input.
6. Move to the selected destination.
7. Render the new slide.
8. Repeat.
```

That's it.

No minimap.

No animations.

No procedural generation.

No semantic understanding.

No AI.

No complicated coordinate system.

Just:

```text
Markdown
   ↓
Slides
   ↓
Exits
   ↓
Exploration
```

If that feels good to use, everything else can come later.

> The current TUI keeps this loop at its core and adds the derived map overlay
> (`Tab`) and optional Soul playback.

---

# The Long-Term Vision

Eventually, the engine could become a general-purpose **explorable document format**.

A document wouldn't necessarily be something you scroll through from top to bottom.

It could be something you **navigate**.

The author creates places.

The author creates connections.

The reader explores them.

The engine provides the space between them.

The author decides what exists.

The engine decides how it is experienced.

And the reader decides where to go.

---

# The Core Feeling

The entire project can be reduced
