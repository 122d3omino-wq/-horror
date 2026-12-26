# ANTON HORROR

Godot 4.3 mobile first-person horror project.

## Source of truth
- Project state and branch rules: PROJECT_CONTEXT.md
- Work queue: ROADMAP.md
- Agent rules: CLAUDE.md
- Exact runtime asset list and hashes: docs/ASSET_MANIFEST.md

## Open the game
Open Anton-Horror/project.godot in Godot 4.3.

## Reproducible asset pipeline
- Granny: tools/characters/make_granny.py
- Grandpa: tools/characters/make_grandpa.py
- House: tools/environment/make_house.py
- Music and ambience: tools/audio/generate_ambience.py
- Asset verification: tools/validate_assets.py

GitHub Actions generates the GLB and WAV outputs before Godot imports the project. The generator scripts and manifest are the source of truth; do not keep alternate copies of generated assets.
