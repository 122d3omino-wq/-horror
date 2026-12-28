# ANTON HORROR — canonical project context

Last audited: 2026-12-26. This file is the single source of truth for coding agents.

## Repository and branches
- Repository: https://github.com/122d3omino-wq/-horror
- Engine: Godot 4.3, mobile 3D, GL Compatibility renderer, Android ARM64.
- Base code branch: codex/sprint1-audited.
- Current integration branch: codex/organized-house-integration.
- main currently contains only the README bootstrap; it is not the playable project.
- dev/anton-horror-port is the earlier port.
- PR #1 and PR #2 are open drafts. Do not merge or retarget them automatically.
- Never push unfinished work to main.

## Runtime entry points
- Project: Anton-Horror/project.godot
- Main scene: Anton-Horror/scenes/main.tscn
- Game flow, imported house loading, interaction and HUD: Anton-Horror/scripts/core/game.gd
- Player controller: Anton-Horror/scripts/player/player.gd
- Multi-touch controls: Anton-Horror/scripts/player/touch_controls.gd
- NPC AI and animation: Anton-Horror/scripts/ai/grandparent.gd
- Audio autoload: Anton-Horror/scripts/audio/audio_manager.gd
- Imported house behaviour: Anton-Horror/scripts/environment/house.gd
- Uncle Sasha generator: tools/characters/make_uncle.py
- Uncle Sasha runtime model: Anton-Horror/models/characters/uncle/Uncle.glb (generated during CI)

## Canonical assets and generators

| Runtime output | Source generator | Expected MD5 |
|---|---|---|
| models/characters/granny/Granny.glb | tools/characters/make_granny.py | 45bd17460a4bb575f169ecee3dc925af |
| models/characters/grandpa/Grandpa.glb | tools/characters/make_grandpa.py | f12aaa9477eb039a5d4bab9cfb3fb854 |
| models/environment/House.glb | tools/environment/make_house.py | regenerated after basement update |
| models/characters/uncle/Uncle.glb | tools/characters/make_uncle.py | 9f384f61088c29f26898590ed7c4811c |

The generators create the runtime GLBs during CI before Godot import. The outputs were compared against the saved source artifacts: Grandpa and House generator outputs are byte-for-byte identical. The Granny generator in the repository has a configurable output path and matches the saved generator source apart from that path handling.

### House content
- 113 nodes, 88 meshes, 24 embedded materials, 10,890 triangles.
- 39 Break_* interactable props.
- 11 Hide_* hiding markers.
- 11 Light_* lamp markers.
- Spawn_player, Spawn_granny and Spawn_grandpa.
- Collision meshes use the -col and -colonly naming convention.

### Character content
Granny and Grandpa contain a skinned rig and Idle-loop, Walk-loop, Run-loop and Catch. Uncle Sasha contains a skinned rig and Idle-loop, Walk-loop, Run-loop, Search-loop and Catch. The runtime NPC loader reads the GLBs from models/characters/.

### Audio content
tools/audio/generate_ambience.py writes horror_music.wav, house_ambience.wav, wood_knock.wav and door_creak.wav into Anton-Horror/audio/.

## Runtime wiring
- game.gd instantiates House.glb and attaches scripts/environment/house.gd.
- Player and NPC spawn positions come from the House Spawn_* markers.
- House Break_* nodes receive runtime collision hitboxes. Breaking one emits a noise signal and increases chaos/anger. After three broken objects, Uncle Sasha activates and assigns a three-spot floor-cleaning punishment. Grandma and Grandpa periodically walk to the shared bedroom or kitchen; these routines pause when danger is high.
- Hide_* markers are used by the hide action.
- Light_* markers receive non-shadow-casting OmniLight3D lights for mobile performance.
- Navigation is baked from imported house collision geometry. Stair access for player and NPCs must be proven by CI gameplay checks.

## Folder map
- Anton-Horror/: Godot project.
- Anton-Horror/models/characters/granny/: Granny runtime output.
- Anton-Horror/models/characters/grandpa/: Grandpa runtime output.
- Anton-Horror/models/environment/: House runtime output.
- Anton-Horror/scripts/: runtime GDScript; preserve existing resource paths unless every reference is updated.
- Anton-Horror/tests/: headless gameplay checks.
- tools/characters/: character generators (Granny, Grandpa, Uncle Sasha).
- tools/environment/: house generator.
- tools/audio/: audio generator.
- tools/validate_assets.py: GLB/hash/content validation.
- docs/: asset manifest and handoff references.
- .github/workflows/: Android build and test pipeline.

## Known issues from the last completed CI run before this integration
- Player stair test failed.
- NPC stair-up and stair-down navigation tests failed.
- Workflow expected exactly 42 PASS lines while the test runner emitted 43 checks; the hard-coded count has been replaced with a dynamic check counter.
- The previous game instantiated a procedural box house; House.glb was not used.
- The previous interaction code targeted procedural props; imported Break_* props were not wired to anger/noise.
- Physical Android testing has not been performed.

## Agent protocol
1. Read this file, ROADMAP.md, CLAUDE.md and docs/ASSET_MANIFEST.md before editing.
2. Use codex/organized-house-integration for this integration unless the owner explicitly chooses another branch.
3. Preserve the three generator output paths and hashes. If a generator changes, inspect the output and update the expected hash deliberately.
4. Do not create duplicate asset folders or alternate copies named final2/new/latest.
5. A generator existing is not proof its output was generated; a GLB in the Library is not a GLB in Git; a successful import is not proof an APK contains the model.
6. After changes, run CI and report the commit SHA, changed files, test totals, APK artifact and remaining device checks.

## Current feature status (2026-12-27)
- Uncle Sasha generator is committed; CI generates and validates his GLB and publishes generated models as an Actions artifact. The binary GLB is not committed as a Git blob yet.
- Random family routines: Grandpa/Grandma go to the bedroom; Grandma sometimes walks to the kitchen for baking.
- Uncle Sasha activates after three break events and assigns the floor-cleaning task (three marked spots).
- Basement geometry and access ramp are generated; navigation and in-game traversal still require CI/gameplay verification.
- Windows are modeled, but opening/breaking them is not implemented.
- Slingshot is planned, not implemented.
