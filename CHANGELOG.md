# Changelog

All notable changes to Shard are recorded here.

## Unreleased

- Added an optional `soul` extra so installing Shard from GitHub with
  `shard[soul] @ git+https://github.com/oct9bre/shard-cli.git` includes Soul
  playback.

## 0.1.0 — 2026-12-19

First public release.

### Added

- Interactive terminal reader (`shard run`) with directional movement,
  history, restart, help, and a discovered-room map overlay (`Tab`).
- Generated map layout: rooms are placed from exits and connectors only join
  adjacent rooms whose declared direction matches.
- Optional Soul playback for slides, with `space` to skip, `s` to replay,
  instant revisits, and a plain Markdown fallback.
- CLI commands: `check`, `graph`, `new`, and `run`, plus `--version`.
- Example worlds: `demo`, `grid` (smallest 2×2 maze), `gk`, and `story`.
- Visual authoring guide in `examples/README.md` and the `examples/grid`
  worked example.
