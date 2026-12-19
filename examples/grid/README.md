# The 2×2 grid

The smallest useful maze. It exists to show how a drawing becomes files.

```
library ──→ study
   ↑           ↑
   │           │
origin  ──→ kitchen
```

- `origin` has `up: library` and `right: kitchen`
- `library` has `down: origin` and `right: study`
- `kitchen` has `left: origin` and `up: study`
- `study` has `left: library` and `down: kitchen`

Run it:

```bash
shard run examples/grid
shard graph examples/grid
shard check examples/grid
```

See `examples/README.md` for the full authoring guide.
