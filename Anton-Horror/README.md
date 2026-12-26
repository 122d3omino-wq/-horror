# ANTON HORROR — Godot project

Open this folder in Godot 4.3. Main scene: scenes/main.tscn.

The build workflow generates these assets before Godot import:
- models/characters/granny/Granny.glb
- models/characters/grandpa/Grandpa.glb
- models/environment/House.glb

Their reproducible sources are in ../tools/. Run python3 tools/validate_assets.py from the repository root to verify generated outputs.

Runtime scripts:
- scripts/core/game.gd: game flow, house instantiation, HUD and noise response.
- scripts/ai/grandparent.gd: NPC navigation, detection and animation.
- scripts/environment/house.gd: breakables, hiding markers and house lights.
- scripts/player/player.gd and scripts/player/touch_controls.gd: player and multi-touch.
- scripts/audio/audio_manager.gd: music, ambience and SFX playback.
