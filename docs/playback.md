# Playback and map

## Moving around

```bash
shard run examples/demo
```

`examples/demo` is a small demonstration world built to exercise every feature:
four exits, loops, dead ends, a long scrollable slide, visited markers and
restart. For the smallest possible maze, try `shard run examples/grid`.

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
following exits from the starting slide and only connects rooms whose direction
matches a declared exit — no coordinates are stored in Markdown. When the map
is larger than the terminal, the arrow keys, `hjkl`, `PageUp`/`PageDown` and
the mouse pan the map without moving the active slide.

![Shard's map overlay showing the discovered demo world](map.png)

## Soul playback

When `soul-cli` is importable, Shard plays each slide through Soul instead of
printing it fully formed. Text arrives with Soul's default typewriter, and `:::`
directives add pacing and atmosphere:

```md
::: fade duration=1.4
The path ends in white dust.
:::
```

`examples/demo` uses `fade`, `echo`, `reveal` and `sweep`. A visited room
renders instantly; `space` skips the current playback and `s` replays it. Pass
`--no-soul` to `shard run` to keep the plain Markdown body, and Shard falls
back to that body automatically when `soul-cli` is not installed.
