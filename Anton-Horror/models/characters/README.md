# Character asset integration

The two supplied, rigged character models are generated from their original source scripts during the Android build:

- `granny/Granny.glb` — Granny, including embedded materials and `Idle-loop`, `Walk-loop`, `Run-loop`, and `Catch` animations.
- `grandpa/Grandpa.glb` — Grandpa, including embedded materials and the same four animation clips.

Source generators are kept in `tools/characters/`. The CI workflow generates both GLBs before Godot imports the project, validates the four animation names, and then packages the imported models into the APK. This keeps the generated binary assets reproducible without committing multi-megabyte generated files.

At runtime, `scripts/grandparent.gd` loads the appropriate GLB based on the NPC node name. Both characters use the embedded GLB materials and their own rigged animations. On capture, the `Catch` animation is played instead of freezing the NPC in its previous locomotion pose.
