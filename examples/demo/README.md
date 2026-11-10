# Demo world

A small world built to exercise every feature of Shard. Start it with:

```bash
shard run examples/demo
```

This `README.md` is ignored by the loader; only slides with frontmatter are
part of the world.

## Things to try

| Feature | Where |
| --- | --- |
| Three exits and one dim arrow | The Threshold (`origin`) |
| All four exits at once | The Corridor (`corridor`) |
| Long slide / scrolling | The Archive (`archive`) — use `PageDown` / `PageUp` |
| Dead ends | The Moon (`moon`), The Forgotten (`forgotten`) — press `b` |
| Loop | The Echo (`echo`) → The Corridor → left again |
| Loop (two ways) | The Workshop (`workshop`) ↔ The Pond / The Stars |
| Visited markers (`●` / `○`) | The Corridor after visiting a few rooms |
| Return marker (`↩`) | Anywhere after moving |
| Help overlay | press `?` |
| Restart at the beginning | press `r` |
| Validation | `shard check examples/demo` |
| Graph view | `shard graph examples/demo` |

## Map

A simplified map. Run `shard graph examples/demo` for the full tree.

```text
origin
├─ up    → sky → right → moon (dead end)
├─ down  → corridor
│          ├─ down  → archive → right → forgotten (dead end)
│          ├─ left  → echo → right → corridor (loop)
│          └─ right → workshop
│                     ├─ up    → pond → right → workshop (loop)
│                     └─ right → stars → down → workshop (loop)
└─ right → garden
           ├─ left  → origin (loop)
           ├─ down  → pond
           └─ right → stars
```

The exact drawing is less important than the idea: exits are local, and the
engine never computes a global map unless you ask it to with `shard graph`.
