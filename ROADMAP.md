# ANTON HORROR — PROJECT ROADMAP & STATUS

Last reviewed: 2026-12-23  
Working branch: `work/atmosphere-and-characters`  
Engine target: Godot 4.3 / Android ARM64 / landscape

This file is the practical source of truth for the next development session. It separates implemented work from work that is merely planned or not yet verified.

## 1. Product target

A compact first-person mobile horror game about Anton, who lives in an old two-storey house with his grandmother and grandfather. The immediate milestone is intentionally narrow:

- A coherent, unsettling old-house interior.
- A proper main menu and usable settings.
- Audible horror music and environmental sound.
- The exact grandmother and grandfather models supplied/approved by the project owner.
- Stable landscape controls and a build that can be installed and played on Android.

Do not expand the game with inventory, puzzles, extra monsters, or unrelated mechanics until this milestone is actually met.

## 2. Status at a glance

| Area | Implemented | Not yet proven / remaining |
|---|---|---|
| Android build | GitHub Actions toolchain, import, smoke test, debug APK export and artifact upload have passed in earlier runs | Latest revision needs a fresh successful run; physical device install and QA |
| Orientation | Project configured for landscape | Verify on multiple phone aspect ratios |
| Main menu | Title, Play, Settings, Exit; HUD hidden behind menu | Verify touch layout and dialog sizing on device |
| Settings | Master volume, music volume and camera sensitivity sliders; values saved in user settings | Confirm all audio controls affect correct buses and persist on Android |
| Music | Original generated horror music and ambience WAV assets are part of the project workflow | Listen on Android; tune loudness and loop transition |
| House | Two floors, rooms/partitions, stairs, furniture, wallpaper/wood surface shader, windows, curtains, doors, clock, photos and warm low-output fixtures | Still primarily procedural geometry; replace key visible furniture/architectural pieces with a small coherent set of real assets and test navigation |
| Grandma | Exact source GLB and texture images have been supplied; loader path and animation lookup exist; fallback silhouette has been improved | Source binary is not yet committed under the expected project path; import and test skeleton, materials, animation and scale |
| Grandpa | Exact FBX and colour/normal/roughness/metallic maps supplied; loader and PBR assignment exist; fallback silhouette has been improved | Source binaries/maps are not yet committed under expected paths; import and test materials, scale, rig and animation |
| NPC AI | Basic wandering and direct pursuit | Direct steering can get blocked by furniture; pathfinding and animation transitions need in-game testing |
| Mobile controls | Touch movement/look/action controls exist | Validate in landscape on a real device |

## 3. Exact character source assets

These are the files the owner supplied. Do not silently substitute unrelated models or redesign their appearance.

### Grandma
- Archive: `old-village-granny.zip`
- Model: `source/Granny.glb` (280,944 bytes)
- Textures: `slav granny faceveamos_1.png`, `slav granny body venete_0.png`
- The GLB contains a skinned mesh and one animation clip according to the asset inspection performed in this conversation.
- Expected runtime path: `Anton-Horror/models/characters/granny/Granny.glb`

### Grandpa
- Archive: `Village_Character_Grandpa.zip`
- Model: `Village_Character_Grandpa.fbx` (993,776 bytes)
- Texture maps: colour, normal, roughness and metallic (source maps are 4096×4096).
- Optimized 2K WebP derivatives were generated during this session for Android packaging, but have not yet been committed.
- Expected runtime paths:
  - `Anton-Horror/models/characters/grandpa/Village_Character_Grandpa.fbx`
  - `Anton-Horror/models/characters/grandpa/Village_Character_Grandpa_color.webp`
  - `Anton-Horror/models/characters/grandpa/Village_Character_Grandpa_normal.webp`
  - `Anton-Horror/models/characters/grandpa/Village_Character_Grandpa_roughness.webp`
  - `Anton-Horror/models/characters/grandpa/Village_Character_Grandpa_metallic.webp`

### Character integration acceptance checks
1. Exact model files are present in Git and Godot imports them without errors.
2. Granny face/body textures render correctly; Grandpa uses the intended PBR maps.
3. Both characters are upright, grounded, facing the correct direction and scaled to the collision capsule.
4. Idle and locomotion animations are visibly playing; no floating, clipping or broken skeleton.
5. The APK contains the imported models and textures.
6. On-device screenshots confirm the result. A successful export alone is not enough.

## 4. Recent work on the development branch

- Landscape orientation configured in `project.godot`.
- Main menu and settings panel implemented; settings persistence added.
- Generated horror score, house ambience, wood knock and door creak are included by the CI workflow.
- House surface shader adds restrained wood grain, plank seams, aged plaster and patterned wallpaper.
- Interior dressing includes two-storey layout, stairs, furniture, windows with cross-frames and curtains, half-open doors, wall clock, family-photo frames, wall sconces and a ceiling fixture.
- Character script now has:
  - expected paths for the exact Granny GLB and Grandpa FBX/PBR maps;
  - recursive AnimationPlayer lookup;
  - preferred idle/walk/run clip selection based on available animation names;
  - model bounds fitting to character height;
  - a more readable temporary fallback silhouette (Grandpa's belly/suspenders/moustache; Grandma's dress/apron/grey bun).
- Important: fallback geometry is still only a temporary fallback. It does not satisfy the final character requirement.

## 5. Current technical constraints

- The source model files are available as conversation uploads, but the currently used GitHub file-writing route has not yet completed a verified binary commit. Do not mark the characters as integrated until the files exist in the repository and the APK contains them.
- Grandpa's 4K source maps are unnecessarily large for the target Android device. Use the generated 2K WebP derivatives where visual quality remains acceptable; retain source files outside the runtime asset folder if repository size permits.
- The house is not a finished hand-authored 3D environment. It remains procedurally assembled. Further improvement should focus on a consistent asset set and spatial composition, not indiscriminately adding more boxes.
- No physical Android QA has been completed in this project record.
- Godot is not installed in the assistant's local container. Use the repository's GitHub Actions workflow for headless import/smoke/export validation, and do not claim editor inspection unless actually performed.

## 6. Next work queue

### P0 — exact character models
- Transfer the supplied Granny GLB, Grandpa FBX and required texture maps into the exact paths above.
- Verify binary integrity and file sizes after commit.
- Run Godot import and inspect logs for FBX/GLB import issues.
- Confirm the imported materials and animation names. If FBX animation is absent, do not invent clip names; inspect the model source and choose a compatible animation source.
- Confirm the exported APK contains the imported model resources.

### P1 — house quality
- Keep the current room layout and improve its composition rather than changing the whole floor plan blindly.
- Add a small curated group of properly licensed assets: realistic doors, chairs/table, kitchen cabinets, lamps, wall trim and a few domestic clutter objects.
- Use matching texture sets and consistent texel density. Target 1K–2K maps for mobile; avoid 4K by default.
- Improve light hierarchy: restrained warm pools from fixtures, cool dark ambient fill, readable silhouettes, soft shadowing. Avoid making the entire scene uniformly brown or uniformly black.
- Test stairs, door openings and room-to-room movement after any geometry changes.

### P2 — audio and usability
- Verify music and ambience are audible on Android, not just present in the APK.
- Confirm master/music controls actually change playback volume.
- Add footstep/pursuit cues only after the movement and chase events are stable.
- Validate landscape HUD, movement pad, look zone and action buttons on the target phone.

### P3 — release verification
- Run the workflow after coherent changes, not after every isolated edit.
- Check every CI step and inspect the first failure if a run fails.
- Download and inspect the resulting APK archive.
- Record run ID, commit SHA, artifact ID, APK size and SHA-256.
- Do not call the game complete until installed and tested on a physical Android device.

## 7. Build instructions

1. Open the repository: https://github.com/fanatzrya-hash/Anton.horror
2. Select branch `work/atmosphere-and-characters`.
3. Open **Actions** → **Build ANTON Android APK**.
4. Open the latest successful run.
5. Under **Artifacts**, download `ANTON-Android-APK`.
6. Extract the ZIP and install `Anton.apk` on an Android device. Android may ask to allow installation from the browser/file manager; only install builds you intentionally downloaded from this repository.
7. Test landscape orientation, menu, settings, music, house navigation and both character models.

## 8. Working rules

- Read this file and `PROJECT_CONTEXT.md` before making further changes.
- Work on `work/atmosphere-and-characters` until the milestone is verified.
- Fetch current file contents and current SHA before each update.
- Keep the exact owner-approved character models; no substitutes.
- Separate “implemented”, “CI passed”, and “tested on Android” in every status report.
- Keep this document current after each substantial work pass.


## 9. Additional research and current engineering pass — 2026-12-23

### Character options reviewed
The project already has owner-approved Granny/Grandpa archives in the conversation upload set. These are the preferred models; they must not be silently replaced. Their binaries have not yet been committed to Git, which is the blocking step for seeing them in the Android build.

Fallback candidates researched in case the supplied assets cannot be transferred/imported:
- Poly Molly Grandma + Grandpa: matched chunky low-poly pair, 25-bone humanoid rigs, built-in Idle/Walk/Run and other clips, GLB/FBX and Godot packages, commercial use under Poly Molly Free License. This is a cohesive pair but is more cartoon-like than the target screenshots. https://polymolly.dev/characters/grandma and https://polymolly.dev/characters/grandpa
- Mint realistic-stylized Grandmother + Grandfather: CC0 GLB, approximately 19k triangles each, visually closer to a moderately detailed stylized human. The pages describe the models as static rather than animated, so they would require rigging/retargeting before use. https://mint.gg/free-3d-models/realistic-grandmother-character and https://mint.gg/free-3d-models/realistic-grandfather-character
- Grab3D Cozy Villager Grandma + Grandpa: CC0, lightweight GLB pair, 13.7k and 11.7k triangles; the page's metadata is inconsistent (describes clips but also says static/no rig), so inspect actual binaries before relying on animation. https://grab3d.com/models/characters/cozy-villager-grandma/ and https://grab3d.com/models/characters/cozy-villager-grandpa/

Decision: keep the owner's supplied models as P0. If binary transfer remains blocked, use Poly Molly as the most coherent rigged fallback pair, but request approval before switching.

### Environment asset research
- Poly Haven has individual worn/vintage furniture models in GLTF with CC0 licensing. Use a curated set of furniture assets rather than importing a giant pack. Example: https://polyhaven.com/a/WoodenTable_01
- Quaternius Ultimate House Interior Pack has 80+ GLB/FBX interior models and is CC0, but its low-poly art style may not match the character target. Use only if a deliberate stylized direction is chosen; do not dump the full pack into the project. https://poly.pizza/bundle/Ultimate-House-Interior-Pack-2SXnFbwFzm

### Code pass
- Local OmniLight3D shadows have been disabled for Android performance; the directional light remains the main shadow-casting light. This is an optimization, not a visual-quality claim. It needs a device performance check.
- Added `CLAUDE.md` with a scoped optional second-agent brief. If Claude is used, it must work in its own branch and open a PR; it must not overwrite this development branch or substitute unapproved character models.
- Latest verified Android CI run before the local-light optimization: run `51420265815`, commit `7d1556b1d86171ec3fb4d902bafeb1827d54b716`, all steps succeeded and artifact `ANTON-Android-APK` was uploaded (29,371,929 bytes; artifact ID `17698548290`). This APK does not contain the owner-approved uploaded character binaries; it is not evidence that the final characters are integrated.
- The local-light optimization has triggered a newer build; record its result only after the workflow completes.
