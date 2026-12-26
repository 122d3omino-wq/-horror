# Claude Code handoff — ANTON HORROR

This file is a scoped engineering brief for an optional second coding agent. Read `ROADMAP.md` and `PROJECT_CONTEXT.md` first.

## Goal

Improve the existing Godot 4.3 Android first-person horror project without replacing the owner's chosen art direction. The immediate milestone is still only:
1. Main menu/settings and audible horror audio.
2. The exact owner-approved Grandma and Grandpa character assets, correctly imported and animated.
3. A coherent, believable two-storey old-house interior with moderate mobile graphics.

Do not expand gameplay scope.

## Non-negotiable constraints

- Work only in a new branch based on `work/atmosphere-and-characters`; do not push to `main` or overwrite the active branch.
- Do not replace the owner's approved Granny/Grandpa models with random alternatives without asking.
- Do not claim a model is integrated unless its actual binary is present in the repository, Godot imports it, and the APK contains it.
- Do not generate humanoids from spheres/capsules as a supposed final result. Existing fallback geometry is temporary only.
- Do not copy proprietary Granny game assets, textures, maps, sounds or extracted files.
- Keep Android performance in mind: target sensible triangle counts, 1K–2K textures, limited real-time shadow-casting lights and no unnecessary 4K textures.
- Avoid bulk edits to `game.gd`; split reusable architecture/furniture into scenes and scripts only where it improves maintainability.
- Preserve existing player controls, interactions, menu/settings, audio manager and export workflow unless a concrete bug requires a change.

## Tasks

### A. Character import audit (highest priority)
- Inspect `Anton-Horror/scripts/grandparent.gd` and the actual imported asset paths.
- Verify model orientation, scale, root transform, skeleton, materials, UVs and animation names from actual imported resources.
- Preserve per-surface materials unless the model demonstrably uses a single texture atlas. If applying PBR maps, do not erase material slots or assign one material blindly to incompatible UV layouts.
- Make animation state changes robust: Idle while stationary, Walk while wandering, Run while chasing. Handle missing clips safely.
- Ensure collision capsules align with feet/head and do not float or clip.
- If approved model binaries are not available in the branch, stop and report exactly which files are missing. Do not silently substitute a different character.

### B. House visual pass
- Review the existing generated floor plan and take screenshots or a scene inspection before changing dimensions.
- Replace the most visible primitive furniture first (sofa, dining chairs/table, kitchen cabinets, beds, wardrobe, lamps) with a small consistent set of licensed GLB assets.
- Prioritize a lived-in old house: aged timber, worn wallpaper, realistic doors/frames, believable furniture proportions, restrained clutter, readable room silhouettes.
- Use one coherent material palette. Avoid the current flat brown look and avoid over-darkening the whole scene.
- Keep navigation openings and stair access clear. Do not block the player or NPCs with decorative meshes.
- Prefer baked/static-looking lighting and only a few shadow-casting lights on Android. Validate the GL Compatibility renderer.

### C. QA
- Run the existing GitHub Actions workflow.
- Inspect import warnings/errors, smoke test, APK export and artifact size.
- Report separately: code changed, CI passed, APK exported, physical device tested.
- Include commit SHA, changed files, risks and what remains unverified.

## Asset leads already researched (not yet integrated)

- Poly Haven furniture models are CC0 and available in GLTF; use individual worn/vintage items rather than importing a giant pack. Example: Wooden Table 01: https://polyhaven.com/a/WoodenTable_01
- Quaternius Ultimate House Interior Pack contains 80+ models, GLB/FBX, CC0, but its low-poly style may clash with the approved character look. Do not import the whole pack blindly: https://poly.pizza/bundle/Ultimate-House-Interior-Pack-2SXnFbwFzm
- The owner's supplied character archives are described in `ROADMAP.md`. Their binaries are not yet in the Git branch. Ask for or use a verified transfer route; never fabricate the files.

## Expected handoff

Open a pull request against `work/atmosphere-and-characters` with a clear summary and evidence. Do not merge automatically. The owner and primary developer will review the diff and run.
