# ANTON HORROR — PROJECT HANDOFF

Last updated: 2026-12-23 (audio/house pass and successful Android build)

## Project target — current agreed scope

Working title: **АНТОН: БАБУШКА И ДЕД**. Godot 4.3, first-person 3D horror game for Android.

The owner has explicitly narrowed the immediate goal. Do NOT expand scope with puzzles, inventory, extra monsters, new systems, or unrelated mechanics.

The next acceptable milestone is a small but coherent horror game with only these priorities:

1. **Atmospheric main menu and audio**
   - Proper title screen with Play, Settings, Exit.
   - Settings: master/music volume and camera sensitivity have been added; runtime/device behavior still needs verification.
   - An original synthesized horror score and house ambience loop; generated WAV assets are now included in the CI export. Playback on a physical Android device remains unverified.
   - Audible in-game ambience and a small set of useful effects (house creaks, footsteps, interaction cues, pursuit tension).
2. **Grandmother and grandfather character models**
   - Replace the current primitive capsule/sphere figures with real, appropriately licensed humanoid assets.
   - Distinct silhouettes, faces, clothing and hair; no placeholder geometric characters.
   - Import the models into Godot and verify skeleton/materials/scale/orientation.
   - Use existing animation clips where available; do not claim animation support until the imported model actually contains usable clips and they play in-engine.
3. **House/environment**
   - Rework the existing box-built house into a coherent old-house interior with a deliberate floor plan, believable proportions, consistent materials, furniture and lighting.
   - Use licensed ready-made assets where practical. The desired mood can be inspired by classic first-person hide-and-seek horror games, but do not copy Granny's proprietary game files, models, textures, maps, sounds or other extracted assets.

No feature expansion beyond these priorities until this milestone is achieved and tested.

## Canonical repository and working branch

- Repository: https://github.com/fanatzrya-hash/Anton.horror
- Default branch: `main`
- Current development branch: `work/atmosphere-and-characters`
- Project root: `Anton-Horror/`
- Main scene: `Anton-Horror/scenes/main.tscn`
- Gameplay: `Anton-Horror/scripts/game.gd`
- Player: `Anton-Horror/scripts/player.gd`
- NPC: `Anton-Horror/scripts/grandparent.gd`
- Audio autoload: `Anton-Horror/scripts/audio_manager.gd`
- Android preset: `Anton-Horror/export_presets.cfg`
- CI workflow: `.github/workflows/anton-horror-apk.yml`

Keep development work on the branch above until the changes are inspected and the APK build is verified. Do not silently push unfinished experiments directly to main.

## Engine / Android

- Godot 4.3 stable, GDScript, 3D, GL Compatibility.
- Android ARM64, package ID `org.openai.antonhorror`.
- CI toolchain: Java 17, Android platform 34, Build Tools 34.0.0, NDK 23.2.8568313, CMake 3.10.2.4988404.
- Workflow output: `Anton-Horror/build/Anton.apk`, artifact `ANTON-Android-APK`.
- Android landscape orientation changed on the development branch: `window/handheld/orientation=0` (LANDSCAPE). This is a configuration change only; verify on a physical Android device and verify that the UI scales correctly. It is not yet a tested result.

## Current implementation (legacy prototype; not the target quality)

- Procedurally generated two-storey house assembled primarily from BoxMesh and primitive shapes.
- First-person movement, keyboard/touch controls.
- Grandma/grandpa are currently primitive procedural meshes built from capsules/spheres; they are placeholders and must be replaced.
- Basic interaction props, anger/chaos counter, simple direct-chase NPC movement.
- Basic main menu remains; the settings dialog was replaced on the development branch with functional master-volume and camera-sensitivity sliders. Values are saved to `user://settings.cfg`. The panel and save/load behavior still need Godot runtime and device verification. Separate music/SFX buses are not yet implemented.
- AudioManager currently generates a low-frequency procedural tone via AudioStreamGenerator. This is not a proper horror soundtrack and the user reported no audible music on device; treat audio as broken until tested on device and replaced with real audio assets.
- Fixed-position UI elements are authored for 1280x720 and require responsive layout work after landscape mode is enabled.
- NPC pursuit is direct steering, not navigation/pathfinding.
- No imported third-party 3D character/environment models or PBR environment textures have yet been integrated.
- No real-device QA has been completed.

## Asset research — candidates, not yet imported

These are source leads only. A link or license description is NOT proof that an asset has been downloaded, imported, or tested.

### Characters
- Grandpa candidate: Poly Pizza model "Grandpa" by scaranto — FBX/GLTF, listed Public Domain (CC0): https://poly.pizza/m/mED3MPaQ6i
- Elderly woman candidate: Sketchfab "Old Village Granny" by Imagine — low-poly, rigged, CC Attribution: https://sketchfab.com/3d-models/old-village-granny-0f2d99b04b1c4918a41c3834a0285891
- User-approved exact asset choices supersede the candidates above: Old Village Granny by Imagine and Old Village Grandpa by atomizr. See the approval section below. Do not substitute other models.
- Do not use proprietary Granny game assets or rips.

### Audio
- Candidate: "lostwave Horror Pack vol.1" by pul1otbabuli, described as CC0, containing ambience, music loops and SFX: https://pul1otbabuli.itch.io/lostwave-horror-pack-vol1
- The full archive is listed at approximately 798 MB. Do NOT import the entire archive into the Android game. Preview and select only a small number of suitable loop/effect files, convert/compress for mobile where appropriate, and preserve the source license/readme.
- User-facing goal is clearly audible ominous ambience/music, not a barely audible generated tone. Implement audio bus controls and test playback on Android.

### General asset policy
- Prefer GLB/GLTF for Godot where the asset's import is clean; FBX is acceptable if needed.
- Verify license per exact asset, retain attribution/license files, and record original source URL.
- Optimize textures and audio for Android; avoid blindly importing large source archives.
- Do not commit assets until download integrity, file format, license, import, and runtime playback/rendering have been checked.

## CI/build status and honesty rules

- GitHub Actions run `51405969935` completed successfully for code revision `b413805ab26c1a757353dffca100649bc12267ac`. All steps passed: Android SDK/toolchain, Godot templates, audio generation, import, smoke test, debug APK export, artifact upload. Artifact `ANTON-Android-APK` (29,192,294 bytes; artifact ID `17692573285`) is available from the run page. This proves export, not device playback or visual quality.
- The APK the user tested exposed serious quality defects: vertical orientation, no audible music, and very primitive NPC/house visuals.
- New development work must trigger a new CI run and inspect the first failing step/log. Do not claim APK is ready unless a successful run and uploaded artifact are verified.
- A headless import/smoke test is not a substitute for in-game testing.
- Do not call the project "finished" until the owner can install and play the tested build on Android.

## Current change log

- Branch `work/atmosphere-and-characters` created from main commit `b0f9e5e64f9e6b008f3427a0762dfd622bb750e1`.
- `Anton-Horror/project.godot`: Android handheld orientation changed from portrait (1) to landscape (0).
- `Anton-Horror/scripts/game.gd`: added settings persistence, master-volume slider, camera-sensitivity slider.
- `Anton-Horror/scripts/player.gd`: mouse and touch camera input now use configurable sensitivity.
- These changes have not yet been built or device-tested.
- The current scope and actual prototype limitations have been documented here.

## Required work sequence

1. Keep this handoff file current after meaningful changes.
2. Finish landscape UI/layout, including menu and touch controls.
3. Replace the non-functional/inadequate audio generator with licensed audio files; add real volume controls and verify playback.
4. Import and integrate the grandmother/grandfather models; inspect actual model assets and animations before adapting NPC scripts.
5. Improve the house visual pass with a consistent licensed asset set and coherent layout.
6. Run Godot import and Android CI; inspect logs and artifact.
7. Test on a real Android device. Record exactly what was tested and what remains broken.

## Working rules

- Read this file before continuing work.
- Work in `fanatzrya-hash/Anton.horror`, on `work/atmosphere-and-characters` until ready to merge.
- Fetch latest file contents and SHA before every GitHub file update.
- Make small, coherent commits. Avoid concurrent writes to the same file.
- Never describe candidate assets as imported assets.
- Never describe a CI export as a playable/finished game.
- Do not add scope beyond menu/settings/audio, character models, and house visual quality until the agreed milestone is reached.


## Addendum — 2026-12-23: actual implementation pass

- Added `tools/generate_ambience.py`, a standard-library Python generator for an original 32-second layered house-horror ambience. It combines filtered air/noise, low room resonances, dissonant bell-like tones and metallic swells; it is not the previous single low-frequency oscillator.
- Updated `Anton-Horror/scripts/audio_manager.gd` to load and loop `res://audio/house_ambience.wav` from the start of the app, including the main menu.
- Updated Android workflow to run the ambience generator before Godot project import, so the WAV is included in the exported APK.
- This is a designed synthesized soundscape, not a third-party recording. It is not yet device-tested; verify actual playback, perceived loudness and loop seam.
- Character model candidates were researched: matched Poly Molly Cozy Home pair (Grandma + Grandpa) and lightweight Grab3D Cozy Villager Grandma + Grandpa. Both candidates are described as rigged/animated and commercially usable under their respective free license/CC0. No model binaries have been downloaded or committed yet; do not describe them as integrated.
- The previous CI workflow was premature because it ran before meaningful content changes. Future APK run should happen after the full menu/audio/model pass, not after isolated configuration edits.

- Main menu rebuilt as a responsive centered layout with title, tagline, Play, Settings and Exit; HUD is hidden behind the menu and shown only after starting the game.
- Added CanvasItem stretch with keep-aspect behavior for landscape UI scaling.

- The Android workflow now attempts to fetch the two rigged CC0 Cozy Villager GLBs from Grab3D at build time into `Anton-Horror/models/characters/`. The exact files are `grandma.glb` and `grandpa.glb`; the workflow checks both downloads are non-empty before import.
- `grandparent.gd` now loads the corresponding GLB scene when present, searches recursively for its AnimationPlayer, and switches Idle/Walk/Run clips based on AI movement. The old primitive figure remains only as a fallback if the model asset is absent.
- This download/import/runtime path is not yet verified. CI run #26 is pending; if the host blocks the downloads or the GLBs import differently than expected, inspect logs and correct the pipeline before claiming the models work.


## Visual reference update — 2026-12-23 (owner-provided screenshots)

The owner supplied two screenshots showing the intended Grandma/Grandpa visual target. Treat these screenshots as the primary art-direction reference:

- Both characters should read as exaggerated, uncanny, semi-realistic stylized elderly humans, similar in broad visual language to the Granny and Grandpa Escape screenshots.
- Grandma: elderly woman, expressive exaggerated face, pale/grey hair swept back, domestic dress/apron, distinctive silhouette; avoid cute friendly villager proportions.
- Grandpa: tall thin elderly man, balding head, prominent moustache and exaggerated face, plain short-sleeve shirt with suspenders and dark trousers; slightly hunched, long-limbed silhouette.
- Shared style: stylized-realistic game characters, detailed skin/clothing materials, readable facial features, strong facial expression, rigged body and usable idle/walk/run animations. Not primitive capsules, not toy/chibi figures, not cozy low-poly villagers.
- Environment quality target: the screenshots' older mobile horror game aesthetic—coherent detailed interior, dark patterned/worn surfaces, readable lighting, textured walls/floors/furniture, not flat brown primitive boxes. Improve quality without copying proprietary Granny game assets.

## Character asset decision correction

- The previously selected Grab3D Cozy Villager Grandma/Grandpa are CC0 and rigged, but their cheerful, cute, flat-colour villager design is materially inconsistent with the owner's supplied reference. They are NOT approved for the final game and must not be used as the intended characters.
- Removed their automatic CI download step and removed their model-loading integration from `grandparent.gd`; do not waste a build on those unsuitable placeholders.
- Better research leads: Sketchfab "Old Village Granny" by Imagine (617 triangles, hand-painted, rigged, CC BY): https://sketchfab.com/3d-models/old-village-granny-0f2d99b04b1c4918a41c3834a0285891 ; Sketchfab "Old Village Grandpa - Stylized Character" by atomizr (CC BY, rigged, stylized semi-realistic 4K PBR per indexed asset description; original model page must be confirmed before download): search title on Sketchfab. These may still not be a perfect style match; inspect both model previews and license metadata before adopting.
- Do not use extracted proprietary Granny game assets, even if reuploaded by a third party with a permissive-looking license. Prefer independently authored models with verifiable creator and license.
- Do not report the characters as integrated until actual GLB/FBX files are in the repository, Godot imports them, materials and scale are checked, and animation clips are verified in-game.


## User-confirmed final character asset choices — 2026-12-23

The user explicitly approved the exact two candidate models previously linked and wants those exact models used, not substitutes or assistant-designed approximations:

1. Grandma: Sketchfab "Old Village Granny" by Imagine — https://sketchfab.com/3d-models/old-village-granny-0f2d99b04b1c4918a41c3834a0285891 . Listing reports 617 triangles, hand-painted textures, rigged, CC BY. Preserve the downloaded model's supplied appearance and textures; do not redesign/rebuild the character. Credit the creator and model URL in the game credits.
2. Grandpa: "Old Village Grandpa - Stylized Character" by atomizr — https://polyzon.org/model/sketchfab/sf-c36bbe5b39364afc95a75ed6d9517e28 . Listing reports CC-BY, downloadable GLB/GLTF, stylized semi-realistic clothing/skin PBR textures and rig. The exact original Sketchfab page/download endpoint still needs to be verified; do not substitute another model.

The pair is not stylistically identical in technical detail (Granny is extremely low-poly at 617 triangles, Grandpa listing describes 4K PBR), so inspect both imported assets in Godot and preserve their authored looks rather than inventing matching redesigns. If necessary, adjust only scene lighting, material import settings and scale/position to integrate them, not their meshes/textures.

## Medium visual quality pass

- `Anton-Horror/scripts/game.gd` now assigns procedural surface materials to architecture: subtle plank/seam/grain variation on floors and stairs, restrained worn-wallpaper/plaster patterning on walls/partitions/ceiling, and more balanced ambient/fog/light levels with shadows enabled on key lights.
- This is a material/lighting improvement using procedural shaders, not a finished art pass and not a substitute for imported props/textures. It must pass Godot 4.3 shader compilation and be checked on Android for frame rate and visual appearance.
- Keep Android on GL Compatibility for broad device support; target a medium preset (readable textures, moderate shadow distance, restrained fog, no expensive desktop-only effects).
- The actual two approved model binaries are NOT yet present in the repository. Do not mark the character task complete until the user-approved exact files are obtained, committed under `Anton-Horror/models/characters/`, imported by Godot, and visibly verified in the scene. The environment used in this session cannot resolve external model download hosts, so no binary has been fabricated or silently substituted.


## Actual progress update — 2026-12-23 (audio + house pass)

- Replaced the earlier ambience-only generator with a multi-asset original audio generator. It now generates:
  - `audio/horror_music.wav`: 40-second stereo original dissonant score with slow layered low strings/drone and sparse high bell-like notes.
  - `audio/house_ambience.wav`: 40-second stereo room tone, filtered air, low structural resonance, irregular creaks and distant knocks.
  - `audio/wood_knock.wav` and `audio/door_creak.wav`: short original interaction cues.
- Updated AudioManager to create separate Music, Ambience and SFX buses, start music and ambience at app launch (including main menu), and expose master/music volume controls and one-shot SFX.
- Updated settings persistence/UI to include a separate music volume slider.
- Expanded the procedural house pass with timber baseboards, ceiling joists, door jambs/lintels, a hall runner and rug border, upstairs trim and a bedside lamp/light. Existing procedural surface shaders and lighting changes remain.
- Added SFX calls for interactions and capture events.
- The CI workflow already runs `tools/generate_ambience.py` before Godot import, so the newly generated WAVs should be included in the APK. This is not yet verified by a completed build or device playback test.
- Current environment attachments include `Granny.glb` plus a Grandpa FBX and 4K colour/normal/roughness/metallic maps. The Grandpa FBX is present as a local uploaded attachment; do not assume it is a final mesh until imported and inspected in Godot. These binary assets have not yet been committed into the GitHub branch. The current GitHub connector supports text file writes and Git blobs but not direct local-file upload; an actual binary upload path still needs to be completed. Do not mark model integration complete.
- House quality remains a procedural prototype with more detail, not a fully asset-authored interior. Further improvement should focus on a consistent material/prop set, not just adding more primitive boxes.


## Verified build — 2026-12-23

- Run: https://github.com/fanatzrya-hash/Anton.horror/actions/runs/51405969935
- Result: success.
- Artifact name: `ANTON-Android-APK`.
- Artifact size: 29,192,294 bytes.
- Artifact ID: `17692573285`.
- Steps confirmed successful: Android toolchain, Godot export templates, generated audio, project import, smoke test, debug APK export, artifact upload.
- Important: this is a successful export of the code revision at `b413805ab26c1a757353dffca100649bc12267ac`. The later handoff-only documentation commit does not change the APK. It has not been installed or listened to on a physical Android device.

## Asset files supplied in conversation

- Grandma archive `old-village-granny.zip`: `source/Granny.glb` plus two original texture images. A standalone `Granny.glb` was also supplied.
- Grandpa archive `Village_Character_Grandpa.zip`: `Village_Character_Grandpa.fbx` plus colour, metallic, normal and roughness 4K maps.
- The files are available in the active conversation runtime at the time of this handoff, but are NOT yet committed into the repository. Do not claim either character is integrated. Need a verified binary-asset transfer into GitHub, then import and inspect in Godot.
- Current `grandparent.gd` still constructs primitive capsule/sphere characters. This is a known major unfinished requirement, not a completed model integration.
- The current procedural house is still prototype geometry. Trim, lighting and procedural surface patterns are incremental improvements, not a fully modeled house.

## Next actions (priority order)

1. Commit the exact supplied Granny GLB and Grandpa FBX + four textures into `Anton-Horror/models/characters/` (or convert Grandpa to GLB while preserving all supplied maps). Keep original creator/license attribution.
2. Update `grandparent.gd` to instantiate the actual model scenes, map animation names after inspecting imported clips, and remove primitive fallback once both models are confirmed.
3. Improve interior using a curated set of real furniture/architectural assets and material maps, not more arbitrary boxes. Keep medium Android performance.
4. Add footsteps and pursuit audio only after movement/AI event hooks are verified.
5. Rebuild and install on Android; listen to music/ambience, inspect landscape UI, NPC appearance and performance.


## APK artifact inspection — 2026-12-23

- Downloaded the exact artifact `ANTON-Android-APK` from successful run `51405969935`.
- ZIP contains `Anton.apk` (29,434,525 bytes).
- Inspected APK archive: Godot imported sample assets exist for all four generated audio files: `horror_music.wav`, `house_ambience.wav`, `wood_knock.wav`, `door_creak.wav`. Therefore the generated audio assets are present inside the exported APK; actual audible playback still requires device testing.
- APK SHA-256: `0eb15cca85740a2760a6558605fef7409f16057db24ba32a26bb09d4707f2001`.
- This APK still contains the primitive NPC implementation because the user-supplied Granny GLB and Grandpa FBX/texture binaries are not yet in the GitHub project. Do not present this as the model-integrated build.


## Work pass — 2026-12-23 evening

- Latest code revision: `a77a8cd461549699a17c087b7b3ac54d7f0c82c6`.
- Android workflow run `51411425178` completed successfully. Godot project import, script smoke test, Android debug export and artifact upload all passed.
- Artifact: `ANTON-Android-APK`, artifact ID `17697185343`, archive size 29,363,262 bytes. APK inside: 29,606,557 bytes. APK SHA-256: `6a65c5dd6fa175200d9d197c83e7cad5aed3e2995f7a686cbb2a2ad8ff6a47db`.
- Verified that APK contains imported sample data for `horror_music.wav`, `house_ambience.wav`, `wood_knock.wav`, and `door_creak.wav`.
- Audio generator updated to a more layered original score: bowed-like low drones, detuned upper strings, sparse inharmonic music-box notes, quiet low pulse and distant low impacts. House ambience and interaction SFX remain separate loops/files.
- House shader now has multi-scale surface variation and improved wood grain/plaster detail. Interior door frames were realigned to the partition openings; kitchen dressing and wall-panel trim were added.
- `grandparent.gd` now has loaders for the exact Granny GLB and Grandpa FBX paths, imported animation playback, and Grandpa PBR map application. Temporary primitive fallback remains only because the binary model files have not yet been committed.
- Exact user-supplied files are mounted in the conversation runtime: `Granny.glb`, `Village_Character_Grandpa.fbx`, and Grandpa 4K colour/normal/roughness/metallic maps. The current GitHub connector can write UTF-8 files and create Git blobs from supplied text/base64, but does not expose a binary-file upload action from the mounted container. Do not claim model integration is finished or remove the fallback. The binary transfer is the remaining blocker.
- The model loader and house changes passed Godot 4.3 import and smoke test, but no physical Android device playback/visual test has been done.


## Latest palette build — 2026-12-23

- Latest code revision: `081b97c8aa0b150b34848583f2f06dc10261dd4d`.
- Android workflow run `51411938826` completed successfully; Android SDK setup, Godot 4.3 import, smoke test, APK export and artifact upload all passed.
- Artifact ID: `17695208320`, archive size 29,363,400 bytes. APK size 29,606,557 bytes. APK SHA-256: `a08befba3c9ccae918a995ad7af906f4d4470d9e50cdc4266665790ec9864322`.
- Verified the new APK includes the generated music, house ambience, wood knock and door creak imported audio samples.
- Latest visual pass moved the house toward the reference's colder old-house look: desaturated grey/charcoal palette, multi-scale aged plaster, repeating wallpaper ornament, and preserved timber floor grain. This is still procedural shading and geometry, not an imported Granny house mesh.
- No Granny/Grandpa binary model assets are present in this APK. The loaders are committed and tested in their missing-asset fallback state; exact model integration remains blocked on binary upload to the repository.


## Asset handoff verification — 2026-12-23

- Rechecked the current conversation uploads. Exact source assets are present:
  - `Granny.glb` (280,944 bytes), with one skinned mesh and one animation clip.
  - `Village_Character_Grandpa.fbx` (993,776 bytes).
  - Grandpa 4K colour, normal, roughness and metallic maps.
  - Granny face/body texture PNGs.
- Both source archives were opened and their contents verified. Grandpa textures can be reduced to 2K WebP for Android packaging while retaining the original maps as source.
- These files are available in the conversation runtime but are not yet tracked in Git. The currently available GitHub connector can create text/base64 blobs, but cannot directly stream a mounted binary file into Git. Do not mark the two character models as integrated until their binary files have been committed and the resulting APK inspected.


## Latest development pass — 2026-12-23

- Added `ROADMAP.md` as a concise project status/handoff file with implemented vs unverified work, exact character source inventory, acceptance checks, build instructions and prioritized next actions.
- `Anton-Horror/scripts/grandparent.gd`:
  - Improved the temporary fallback silhouettes so they read more clearly as two different elderly characters: Grandpa has a heavier belly, suspenders and moustache; Grandma has a dress, apron and grey bun.
  - Added nose, ears, eyes and brows to the temporary fallback faces.
  - Added animation-name selection for idle / walk / run based on clips actually present in the imported scene, instead of always playing the first clip.
  - Important: this fallback is not the final model integration. Exact Granny GLB and Grandpa FBX binaries still need to be committed to their expected paths.
- `Anton-Horror/scripts/game.gd`:
  - Added old family-photo frames and subdued warm wall sconces.
  - Added a ceiling fixture with low-output warm lighting to break up the flat ambient illumination.
  - Existing architecture dressing includes framed windows, curtains, half-open doors, staircase handrails/balusters and timber trim.
- The current house remains a procedural environment, not a fully modeled imported house. Further work should prioritize licensed furniture/architecture assets and a coherent visual pass rather than indiscriminate primitive additions.
- The supplied Granny and Grandpa archives were re-opened and their contents verified. Grandpa source maps are 4K; 2K WebP derivatives were generated for Android use. These generated derivatives and source binaries have not yet been committed into the repository.
- No new Android build result is being claimed for these latest commits. The workflow must complete successfully and the resulting APK must be inspected before reporting a new build as available.
