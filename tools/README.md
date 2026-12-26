# Build tools

- characters/make_granny.py: generates Granny's rigged GLB.
- characters/make_grandpa.py: generates Grandpa's rigged GLB.
- environment/make_house.py: generates the two-storey House GLB.
- audio/generate_ambience.py: generates music, ambience and interaction WAV files.
- validate_assets.py: checks GLB headers, hashes, rigs, animation clips and house markers.

GitHub Actions runs these tools before Godot imports the project. Do not generate into arbitrary folders or change output names without updating the asset manifest and CI.
