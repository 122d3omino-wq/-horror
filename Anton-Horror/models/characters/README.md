# Character models

The exact runtime models are generated from the repository's reproducible source scripts before Godot imports the project:

- granny/Granny.glb from tools/characters/make_granny.py
- grandpa/Grandpa.glb from tools/characters/make_grandpa.py

Both outputs must contain a skinned rig and these exact clips: Idle-loop, Walk-loop, Run-loop and Catch.

The runtime loader is scripts/grandparent.gd. It selects the model by NPC node name and plays imported clips. CI validates each GLB header, expected hash, rig and animation names. Do not add a second copy under a different filename.
