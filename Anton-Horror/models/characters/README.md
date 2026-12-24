# Character asset integration

The runtime loader expects these exact original user-supplied assets:

- `granny/Granny.glb` — the supplied rigged Granny model, including its embedded materials and animation.
- `grandpa/Village_Character_Grandpa.fbx` — the supplied Grandpa character FBX.
- `grandpa/Village_Character_Grandpa_color.webp`
- `grandpa/Village_Character_Grandpa_normal.webp`
- `grandpa/Village_Character_Grandpa_roughness.webp`
- `grandpa/Village_Character_Grandpa_metallic.webp`

The Grandpa maps are applied by `scripts/grandparent.gd` to the imported FBX mesh. The GLB and FBX are loaded as imported PackedScenes. The Granny loader plays the first imported AnimationPlayer clip if present; Grandpa does the same if its FBX contains a clip.

The binary originals are currently present in the ChatGPT conversation runtime but have not yet been committed into this repository. Do not remove the temporary fallback until both imported models are present and a successful Godot import confirms the paths and skeletons. Once binary files are added, re-run the Android workflow and inspect both characters in the exported game.

Keep original creator/license metadata with the assets when known. Do not re-export or replace these models with generated lookalikes.
