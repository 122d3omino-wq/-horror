# ANTON HORROR — agent rules

Read PROJECT_CONTEXT.md, ROADMAP.md and docs/ASSET_MANIFEST.md before changing anything.

## Repository rules
- Repository: 122d3omino-wq/-horror.
- Current integration branch: codex/organized-house-integration.
- Do not work on main, merge PRs, or rewrite another agent's branch.
- Keep one canonical copy of each runtime asset. Do not create final/latest/numbered duplicates.
- Keep Godot resource paths, generator outputs, manifest and CI in sync.

## Canonical asset pipeline
- Granny: tools/characters/make_granny.py -> Anton-Horror/models/characters/granny/Granny.glb.
- Grandpa: tools/characters/make_grandpa.py -> Anton-Horror/models/characters/grandpa/Grandpa.glb.
- House: tools/environment/make_house.py -> Anton-Horror/models/environment/House.glb.
- Audio: tools/audio/generate_ambience.py -> Anton-Horror/audio/.
- Validate with python3 tools/validate_assets.py before Godot import.

## Integration requirements
- Main game must instantiate House.glb, not recreate the old box-built layout.
- Use House Spawn_*, Hide_*, Light_* and Break_* nodes; do not maintain a second hard-coded floor plan.
- Break_* objects must have usable collision hitboxes and emit noise when broken.
- Both grandparents must load the expected GLBs and use actual imported clips.
- Preserve Android GL Compatibility and mobile performance; do not add real-time shadows to every lamp.

## Verification
Run GitHub Actions. Report separately: generation, GLB validation, Godot import, gameplay tests, APK export, artifact upload and physical-device testing. Include exact failing test names and log URLs. Never claim success based only on source inspection.
