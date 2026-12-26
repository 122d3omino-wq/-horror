# Build tools

## Canonical generators
- characters/make_granny.py: Granny rigged GLB; requires Blender 4.0-compatible glTF exporter.
- characters/make_grandpa.py: Grandpa rigged GLB.
- environment/make_house.py: two-storey House GLB.
- audio/generate_ambience.py: music, ambience and interaction WAV files.
- validate_assets.py: checks GLB headers, hashes, rigs, animation clips, house markers and audio outputs.

## Generate locally

Run from the repository root. Python generators require numpy and Pillow.

\`\`\`bash
python3 -m pip install numpy pillow
mkdir -p Anton-Horror/models/characters/granny Anton-Horror/models/characters/grandpa Anton-Horror/models/environment

GRANNY_OUTPUT="$PWD/Anton-Horror/models/characters/granny/Granny.glb" \
  blender --background --python tools/characters/make_granny.py

python3 tools/characters/make_grandpa.py Anton-Horror/models/characters/grandpa/Grandpa.glb
python3 tools/environment/make_house.py Anton-Horror/models/environment/House.glb
python3 tools/audio/generate_ambience.py
python3 tools/validate_assets.py
\`\`\`

Then open Anton-Horror/project.godot in Godot 4.3.

GitHub Actions runs the same sequence before Godot imports the project. Do not generate into arbitrary folders or change output names without updating the asset manifest, game loaders and CI.
