# Runtime scripts

Keep runtime scripts grouped by system as follows:
- game.gd: scene orchestration, game state, menu, HUD, house wiring.
- player.gd and touch_controls.gd: first-person controller and mobile input.
- grandparent.gd: Granny/Grandpa AI and animation state.
- audio_manager.gd: music, ambience and effects.
- environment/house.gd: imported house lights, breakable props and hiding markers.

These resource paths are referenced by project.godot, scenes/main.tscn and game.gd. If moving one, update every reference and run the Godot import workflow.
