# Runtime script layout

- core/game.gd: scene orchestration, game state, menu, HUD and house wiring.
- player/player.gd and player/touch_controls.gd: first-person controller and mobile input.
- ai/grandparent.gd: Granny/Grandpa navigation, detection and animation state.
- audio/audio_manager.gd: music, ambience and SFX playback.
- environment/house.gd: imported house lights, breakable props and hiding markers.

Resource references are wired in project.godot, scenes/main.tscn and core/game.gd. If moving one, update every reference and run the Godot import workflow.
