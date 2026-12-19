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
| Status bar (`step`, visited count) | Bottom of the screen after moving |
| Help overlay | press `?` |
| Skip / replay Soul playback | `space` / `s` |
| Restart at the beginning | press `r` |
| Validation | `shard check examples/demo` |
| Graph view | `shard graph examples/demo` |

## Soul playback

With `soul-cli` installed, slides play through Soul. The demo exercises four
directives:

| Slide | Directive |
| --- | --- |
| The Pond (`pond`) | `reveal` with a `~` mask |
| The Stars (`stars`) | `sweep` in warm gold |
| The Moon (`moon`) | `fade` |
| The Echo (`echo`) | `echo` repeats a line, then lets it fade |

Visited rooms render instantly; use `space` to skip and `s` to replay. Run
`shard run --no-soul examples/demo` for plain Markdown.

## Map

A simplified map. Run `shard graph examples/demo` for the full tree.

```text
origin
├─ up    → sky → right → moon (dead end)
├─ down  → corridor
│          ├─ down  → archive → right → forgotten (dead end)
│          ├─ left  → echo → right → corridor (loop)
│          └─ right → pond
│                     ├─ up    → garden → left → origin (loop)
│                     └─ right → workshop
│                                ├─ left → pond (loop)
│                                └─ up   → stars → left → garden (loop)
└─ right → garden
           ├─ left  → origin (loop)
           ├─ down  → pond
           └─ right → stars
```

The demo world is drawn on a consistent grid, so the `Tab` map shows every
exit as a real neighbouring room:

```text
               sky ───────── moon
                │
             origin ─────── garden ───── stars
                │              │           │
   echo ─── corridor ─────── pond ──── workshop
                │
             archive ───── forgotten
```

The grid is derived from the exits, not drawn by hand: `sky` is above
`origin` with `moon` to its right, `corridor` is below `origin`, and `echo`
sits to the left of `corridor`.

Exits are local; the map is derived from them.
