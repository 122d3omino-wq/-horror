# Rescued real assets (2026-12-25)

User-supplied GLB binaries committed on this branch:

| File | Path | Size |
|------|------|------|
| Granny | `models/characters/granny/Granny.glb` | ~1.27 MB |
| Grandpa | `models/characters/grandpa/Grandpa.glb` | ~3.71 MB |
| House | `models/environment/House.glb` | ~3.23 MB |

## Animations

Both characters include: `Idle-loop`, `Walk-loop`, `Run-loop`, `Catch`.

`grandparent.gd` already loads these paths and matches animation names by substring.

## House

`House.glb` has 88 meshes, collision nodes (Stairs, doors, furniture) and breakable props (`Break_vase_*`, `Break_plate_*`).
