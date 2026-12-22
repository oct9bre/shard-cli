# Commands

| Command | What it does |
| --- | --- |
| `shard run [PATH]` | Explore a directory of slides interactively |
| `shard check [PATH]` | Validate ids, exits, start node, reachability and orphans |
| `shard graph [PATH]` | Print the navigation graph from the starting slide |
| `shard new PATH` | Create a starter world with two linked slides |
| `shard --version` | Print the version |

`run`, `check` and `graph` default to the current directory and accept
`--start ID` to choose the starting slide (default `origin`). `run` also takes
`--soul` / `--no-soul` to control Soul playback. `new` uses `--force` to write
into a non-empty directory.

## Start a new world

```bash
shard new my-story
shard run my-story
```

Creates a directory with two linked starter slides and a commented frontmatter
template.

## Verified path

```bash
shard check my-story
shard graph my-story
shard run my-story
```
