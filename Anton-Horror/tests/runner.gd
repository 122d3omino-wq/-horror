extends Node
# Headless gameplay tests. The runner lives under root so it survives scene reloads.
var failures := 0
var checks := 0
var game

func check(ok: bool, what: String) -> void:
 checks += 1
 print(("PASS  " if ok else "FAIL  ") + what)
 if not ok: failures += 1

func frames(n: int) -> void:
 for i in n:
  await get_tree().physics_frame

func load_game() -> void:
 await frames(5)
 game = get_tree().current_scene

func touch(index: int, pos: Vector2, pressed: bool) -> void:
 var e := InputEventScreenTouch.new()
 e.index = index
 e.position = pos
 e.pressed = pressed
 game.touch._input(e)

func drag(index: int, pos: Vector2, rel: Vector2) -> void:
 var e := InputEventScreenDrag.new()
 e.index = index
 e.position = pos
 e.relative = rel
 game.touch._input(e)

func park_npcs() -> void:
 for n in game.npcs:
  n.set_physics_process(false)
  n.global_position = Vector3(30, 1, 30)

func walk(yaw: float, n: int) -> void:
 game.player.rotation.y = yaw
 game.player.mobile_move.forward = true
 await frames(n)
 game.player.mobile_move.forward = false

func _ready() -> void:
 get_tree().change_scene_to_file("res://scenes/main.tscn")
 await load_game()
 check(game != null and game.has_method("start_game"), "main scene and scripts load")
 check(game.menu != null and not game.hud.visible, "main menu shown on launch")
 check(AudioManager.music_mode=="menu" and AudioManager.menu_music_player.playing, "dedicated menu music is active")
 check(game.house != null, "imported House.glb is loaded")
 check(game.house.get("breakables").size() == 39, "39 breakable props are registered")
 check(game.house.get("hide_spots").size() == 11, "11 hiding spots are registered")
 check(game.house.find_children("*","StaticBody3D",true,false).size() >= 44, "house collision meshes and breakable hitboxes are imported")
 check(game.npcs.size() == 3 and game.npcs[0].model_loaded and game.npcs[1].model_loaded and game.npcs[2].model_loaded, "Granny, Grandpa and Uncle Sasha GLBs are loaded")
 check(game.npcs[2].is_uncle and not game.npcs[2].uncle_active, "Uncle Sasha waits for repeated noise before activating")
 var granny_animations: Array = game.npcs[0].animation_player.get_animation_list() if game.npcs[0].animation_player != null else []
 var grandpa_animations: Array = game.npcs[1].animation_player.get_animation_list() if game.npcs[1].animation_player != null else []
 var uncle_animations: Array = game.npcs[2].animation_player.get_animation_list() if game.npcs[2].animation_player != null else []
 var required_animations := ["Idle-loop", "Walk-loop", "Run-loop", "Catch"]
 var granny_has_animations := true
 var grandpa_has_animations := true
 for animation_name in required_animations:
  granny_has_animations = granny_has_animations and game.npcs[0].animation_player != null and game.npcs[0].animation_player.has_animation(animation_name)
  grandpa_has_animations = grandpa_has_animations and game.npcs[1].animation_player != null and game.npcs[1].animation_player.has_animation(animation_name)
 var uncle_has_animations: bool = game.npcs[2].animation_player != null and game.npcs[2].animation_player.has_animation("Search-loop")
 check(granny_has_animations and grandpa_has_animations and uncle_has_animations, "all imported character animations are available in Godot (Granny: %s; Grandpa: %s; Uncle: %s)" % [granny_animations, grandpa_animations, uncle_animations])
 check(game.house.get_node_or_null("Spawn_basement") != null, "basement spawn marker exists")
 game.start_game()
 check(AudioManager.music_mode=="gameplay", "menu music transitions to gameplay score")
 await frames(30)
 var p = game.player
 game.anger=100.0
 game.npcs[0].global_position=p.global_position+Vector3(2.0,0.0,0.0)
 await frames(2)
 check(AudioManager.music_mode=="chase", "visible angry NPC automatically triggers chase music")
 game.anger=0.0
 await frames(2)
 check(AudioManager.music_mode=="gameplay", "chase score fades back when pursuit ends")

 # Stairs
 park_npcs()
 p.global_position = Vector3(1.2, 0.95, 2.25)
 await walk(0.0, 120)
 check(p.global_position.y > 3.4, "player climbs imported stair ramp (y=%.2f)" % p.global_position.y)
 await walk(PI, 120)
 check(p.global_position.y < 1.2, "player walks back down imported ramp (y=%.2f)" % p.global_position.y)

 # Multitouch
 p.global_position = Vector3(4.2, 3.9, 2.6)
 var yaw: float = p.rotation.y
 var run: Vector2 = game.touch.rect_of("sprint").get_center()
 touch(0, game.touch.rect_of("forward").get_center(), true)
 touch(1, run, true)
 touch(2, Vector2(700, 300), true)
 drag(2, Vector2(750, 300), Vector2(50, 0))
 check(p.mobile_move.forward and p.mobile_sprint and p.rotation.y != yaw, "move + sprint + look with 3 fingers")
 touch(1, run, false)
 check(p.mobile_move.forward and not p.mobile_sprint, "lifting one finger keeps the others")
 game.touch.release_all()
 check(not p.mobile_move.forward, "release_all clears input")

 # Hiding is held at the hide marker without leaving the camera underground or in a wall.
 var hide_spot: Node3D = game.house.hide_spots[0]
 p.global_position = hide_spot.global_position + Vector3(0.8, 0.0, 0.0)
 await frames(3)
 game.toggle_hide()
 check(p.hidden and p.global_position.distance_to(hide_spot.global_position) < 1.0, "player snaps safely into a hiding spot")
 check(absf(p.rotation.y-hide_spot.global_rotation.y) < 0.02 and is_equal_approx(p.get_node("Head/Camera3D").fov,62.0), "hiding faces the opening with a narrow peek view")
 check(game.hud.find_child("HideOverlay", true, false) != null, "hiding shows a clear stealth overlay")
 var hide_yaw:float=p.rotation.y
 game.touch.player.look(Vector2(50.0,0.0))
 check(absf(wrapf(p.rotation.y-hide_yaw,-PI,PI))>0.0 and absf(wrapf(p.rotation.y-hide_spot.global_rotation.y,-PI,PI))<=0.48, "camera can peek through the opening without turning away")
 game.toggle_hide()
 check(not p.hidden and game.hud.find_child("HideOverlay", true, false) == null, "leaving hiding restores normal camera controls")

 # Layout on wide, 4:3 and base screens
 for screen in [Vector2i(1600, 720), Vector2i(1280, 960), Vector2i(1280, 720)]:
  get_tree().root.content_scale_size = screen
  get_tree().root.size = screen
  await frames(3)
  var view: Vector2 = game.touch.size
  var inside := true
  for key in game.touch.LAYOUT:
   inside = inside and Rect2(Vector2.ZERO, view).encloses(game.touch.panels[key].get_rect())
   for other in game.touch.LAYOUT:
    if key < other: inside = inside and not game.touch.rect_of(key).intersects(game.touch.rect_of(other))
  var right: float = view.x - game.touch.rect_of("action").end.x
  var cross: Control = game.hud.find_child("Crosshair", true, false)
  check(inside and is_equal_approx(right, 30.0), "buttons fit %s without overlap" % view)
  check(cross.get_rect().get_center().distance_to(view / 2) < 1.0, "crosshair centred at %s" % view)
 get_tree().root.content_scale_size = Vector2i(1280, 720)

 # NPC grounding and navigation
 var granny = game.npcs[0]
 granny.global_position = Vector3(-4.0, 0.91, 0.9)
 granny.set_physics_process(true)
 await frames(30)
 var feet: float = granny.global_position.y - granny.HALF_HEIGHT
 check(absf(feet) < 0.02, "NPC capsule rests on floor (feet %.3f)" % feet)
 var lowest := INF
 for mesh in granny.visual_root.find_children("*", "MeshInstance3D", true, false):
  var box: AABB = mesh.global_transform * mesh.get_aabb()
  lowest = minf(lowest, box.position.y)
 check(absf(lowest) < 0.02, "NPC visual touches floor (lowest %.3f)" % lowest)

 var routes := {
  "through a doorway": [Vector3(-4.0, 0.91, 0.9), Vector3(-2.8, 0.91, 0.9)],
  "across the whole ground floor": [Vector3(-4.0, 0.91, 0.9), Vector3(4.0, 0.91, 1.0)],
  "up the stairs": [Vector3(1.2, 0.91, 2.25), Vector3(1.2, 3.91, -2.25)],
  "down the stairs": [Vector3(1.2, 3.91, -2.25), Vector3(1.2, 0.91, 2.25)],
 }
 for label in routes:
  granny.global_position = routes[label][0]
  granny.repath = 0.0
  p.global_position = routes[label][1]
  p.set_physics_process(false)
  granny.anger = 100.0
  granny.target = p
  var best := INF
  for i in 900:
   granny.anger = 100.0
   granny.target = p
   # keep game logic from ending the run when she arrives
   game.caught = true
   await get_tree().physics_frame
   best = minf(best, granny.global_position.distance_to(p.global_position))
   if best < 1.15: break
  check(best < 1.15, "NPC reaches player " + label + " (closest %.2f)" % best)
 game.caught = false
 granny.set_physics_process(false)

 # No catching through a wall
 game.anger = 100.0
 granny.anger = 100.0
 granny.global_position = Vector3(-1.5, 0.91, 0.0)
 p.global_position = Vector3(-2.5, 0.91, 0.0)
 await frames(3)
 check(not game.caught, "not caught through a wall while aggressive (visible: %s)" % game._can_see_player(granny))
 game.anger = 0.0
 granny.anger = 0.0

 # Catching still works where it should be possible
 game.caught = true # only the ray is tested here
 for spot in [["on the stairs", Vector3(1.2, 2.0, 0.0)], ["upstairs", Vector3(4.2, 3.91, 2.6)]]:
  granny.global_position = spot[1]
  p.global_position = spot[1] + Vector3(0.6, 0, 0)
  await get_tree().physics_frame
  check(game._can_see_player(granny), "visibility ray is clear " + spot[0])

 game.anger = 0.0
 granny.anger = 0.0
 game.caught = false
 p.global_position = Vector3(4.2, 3.91, 2.6)
 granny.global_position = p.global_position + Vector3(0.8,0,0)
 await frames(3)
 check(not game.caught, "NPC does not catch by proximity before noise")
 granny.global_position = Vector3(30, 1, 30)
 game.caught = false

 # Settings and audio
 game.show_settings()
 await frames(3)
 var sliders: Array = game.find_children("*", "HSlider", true, false)
 check(sliders.size() == 3, "settings has 3 sliders")
 sliders[0].value = 0.5
 sliders[1].value = 0.25
 sliders[2].value = 1.5
 var cfg := ConfigFile.new()
 cfg.load("user://settings.cfg")
 check(is_equal_approx(cfg.get_value("audio", "music_volume", -1.0), 0.25), "settings are saved")
 check(absf(AudioServer.get_bus_volume_db(AudioServer.get_bus_index("Music")) - linear_to_db(0.25)) < 0.1, "music slider drives Music bus")
 check(absf(AudioServer.get_bus_volume_db(0) - linear_to_db(0.5)) < 0.1, "master slider drives Master bus")
 check(p.look_sensitivity_scale == 1.5, "sensitivity applied")
 check(AudioManager.music_player != null and AudioManager.music_player.playing, "music stream is playing")
 check(AudioManager.ambience_player != null and AudioManager.ambience_player.playing, "ambience stream is playing")
 check(AudioManager.streams.has("res://audio/break_glass.wav") and AudioManager.streams.has("res://audio/break_prop.wav"), "break prop and glass cues are loaded")
 check(AudioManager.streams.has("res://audio/menu_music.wav"), "original menu theme is loaded")
 check(AudioManager.streams.has("res://audio/chase_music.wav"), "original chase music is loaded")
 AudioManager.set_chase_active(true)
 check(AudioManager.music_mode=="chase" and AudioManager.chase_music_player.playing, "chase music can switch on")
 AudioManager.set_chase_active(false)
 check(AudioManager.music_mode=="gameplay", "chase music returns to the calm theme")

 # Imported house interaction and noise response
 p.global_position = Vector3(-4.2, 1.7, 3.8)
 p.rotation.y = 0.0
 p.pitch = -0.68
 p.get_node("Head").rotation.x = -0.68
 await frames(3)
 game.chaos = 2
 var chaos_before: int = game.chaos
 for npc in game.npcs:
  npc.bark_cooldown=0.0
 game.interact_action()
 check(game.chaos == chaos_before + 1, "action button breaks an imported house prop")
 check(game.anger >= 25.0 and game.npcs[0].investigation_timer > 0.0, "breaking a prop alerts the grandparents")
 check(game.npcs[2].uncle_active and game.cleaning_task_active and game.house.cleaning_spots.size() == 3, "third noise activates Uncle Sasha and assigns floor cleaning")
 for spot in game.house.cleaning_spots.duplicate():
  game.house.clean_from_collider(spot.get_node("CleaningTarget"))
 check(not game.cleaning_task_active and game.cleaning_task_done == 3, "cleaning all three spots completes Uncle Sasha's punishment")
 check(game.anger_decay_delay >= 11.9, "alarm remains active after the player makes noise")
 game.npc_bark(game.npcs[0],"noise")
 check(game.msg.begins_with("Бабушка:"), "grandparent has original Russian subtitle barks")
 var anger_before_decay: float = game.anger
 game.anger_decay_delay = 0.0
 await frames(60)
 check(game.anger < anger_before_decay, "unresolved agitation decays over time")

 # Slingshot
 var ammo_before: int = game.slingshot_ammo
 game.use_slingshot()
 check(game.slingshot_ammo == ammo_before - 1, "slingshot consumes one stone per shot")
 game.npcs[0].stun(1.0)
 check(game.npcs[0].stun_timer > 0.0, "slingshot stun state is applied to an NPC")
 await frames(65)
 check(game.npcs[0].stun_timer == 0.0, "slingshot stun expires automatically")

 # Caught screen, restart, menu
 for button_name in ["Restart", "MainMenu"]:
  if not game.started:
   game.start_game()
  await frames(3)
  game.anger = 35.0
  for npc in game.npcs:
   npc.anger = 35.0
  game.player.global_position = Vector3(4.2, 3.9, 2.6)
  game.npcs[0].global_position = Vector3(5.0, 3.9, 2.6)
  await frames(5)
  check(game.caught, "catching works before " + button_name)
  var button = game.hud.find_child(button_name, true, false)
  check(button != null, button_name + " button exists")
  if button == null:
   continue
  var caught_overlay: Control = game.hud.find_child("CaughtOverlay", true, false)
  check(caught_overlay != null, "caught overlay exists")
  if caught_overlay != null:
   var shown: Array = caught_overlay.find_children("*", "Label", true, false)
   check(shown.size() > 0 and shown[0].text.contains("\n") and not shown[0].text.contains("\\n"), "caught text has a real line break")
  var parked: Vector3 = game.npcs[1].global_position
  await frames(20)
  check(game.npcs[1].global_position == parked and not game.npcs[1].is_physics_processing(), "NPCs stop after the catch")
  var old = game
  button.pressed.emit()
  await load_game()
  check(game != old and not game.caught and game.chaos == 0, button_name + " gives a fresh game state")
  if button_name == "Restart":
   check(game.started and game.hud.visible, "restart goes straight into play")
  else:
   check(not game.started and game.menu != null, "main menu is shown")

 DirAccess.remove_absolute(ProjectSettings.globalize_path("user://settings.cfg"))
 print("CHECKS: %d" % checks)
 print("FAILURES: %d" % failures)
 get_tree().quit(1 if failures else 0)
