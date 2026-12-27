# ANTON HORROR — roadmap

Updated 2026-12-26. PROJECT_CONTEXT.md is the canonical file map and branch reference.

## P0 — finish imported house integration
- [x] Add reproducible House.glb generator to the repository.
- [x] Instantiate House.glb from the main game.
- [x] Read player and NPC spawn positions from house markers.
- [x] Register Break_* props and Hide_* markers.
- [x] Connect breakable-object noise to NPC anger/targeting.
- [ ] Verify imported collision meshes and navigation bake in Godot 4.3.
- [ ] Fix player and NPC stair navigation tests if they fail.

## P1 — validate character models
- [x] Keep the exact Granny and Grandpa generator sources in the repository.
- [x] Validate GLB headers, hashes, rigs and animation names in CI.
- [ ] Verify both imported models render at the correct scale and orientation in-game.
- [ ] Verify Idle-loop, Walk-loop, Run-loop and Catch play correctly in Godot.
- [ ] Confirm the exported APK includes all three generated GLBs.

## P2 — gameplay polish
- [ ] Tune hearing distance and reaction delay so noise attracts the grandparents without unfair global detection.
- [ ] Verify hiding works at every Hide_* marker.
- [ ] Verify breakable props have useful hitboxes and readable feedback.
- [ ] Review mobile lighting/performance with the imported house and animated characters.
- [ ] Test restart, main menu, settings and touch controls on a physical Android device.

## P3 — release
- [ ] All headless gameplay checks pass.
- [ ] Android APK export and artifact upload pass.
- [ ] Install the APK on Android and verify landscape orientation, touch, audio, house navigation, models and animations.
- [ ] Record tested APK SHA-256 and workflow URL.

## P4 — Uncle Sasha and expanded house (2026-12-27)
- [x] Add Uncle Sasha character generator with Idle, Walk, Run, Search and Catch animations.
- [x] Generate and validate Uncle Sasha GLB in CI; publish generated model artifact.
- [x] Add occasional sleep routines for Grandma and Grandpa.
- [x] Add Grandma kitchen/baking routine.
- [x] Activate Uncle Sasha after repeated noise and assign a three-spot floor-cleaning punishment.
- [x] Add basement geometry, ramp access, spawn marker and lighting to the house generator.
- [ ] Verify basement import, navigation and traversal in Godot 4.3.
- [ ] Add window opening/breaking interactions (window geometry already exists).
- [ ] Add slingshot item, limited ammo, projectile and temporary Granny stun.
- [ ] Add further Uncle Sasha chores and task completion feedback.
- [ ] Commit the generated Uncle.glb binary to Git (currently reproducibly generated in CI; model also published as an Actions artifact).
