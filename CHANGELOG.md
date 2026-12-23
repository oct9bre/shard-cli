# Changelog

All notable changes to Shard are recorded here.

## Unreleased

- The map overlay is pannable: it uses a `ScrollableContainer` and a
  non-wrapping canvas, so worlds larger than the terminal scroll on both axes
  with the arrow keys, `hjkl`, PageUp/PageDown and the mouse without moving the
  active slide. The legend no longer wraps.
- Soul playback accepts any Textual host, not just `ShardApp`: `SoulStage.show`
  only calls `follow_output()` when the running app provides it, and `SoulOutput`
  resolves the cross-thread bridge through the host's running app. Unknown
  inline Soul styles such as `soul.fade` render as plain text instead of
  raising.
- Shared Soul markup helpers live in `shard.core.markup` (`strip_soul_markup`
  and length-preserving `mask_soul_markup`); the plain Markdown fallback now
  strips inline `[fade:...]...[/fade]` tags as well as `:::` fences, leaving
  code and inline code untouched.
- Selection colours for `Screen` and `Input` follow Shard's Tokyo Night
  palette instead of Textual's default.
- `shard check` now reports orphan files: slides whose id no exit references,
  computed from in-degree over the full slide dependency graph while excluding
  the starting slide.
- Strict mypy typing across the package (`py.typed` marker), with no `Any`
  annotations in `src/`.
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
- Example worlds: `demo`, `grid` (smallest 2×2 maze), and `story`.
- Visual authoring guide in `examples/README.md` and the `examples/grid`
  worked example.
