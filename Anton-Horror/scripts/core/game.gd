extends Node3D
const PLAYER=preload("res://scripts/player/player.gd")
const NPC=preload("res://scripts/ai/grandparent.gd")
const TOUCH=preload("res://scripts/player/touch_controls.gd")
const HOUSE_SCRIPT=preload("res://scripts/environment/house.gd")
var touch
var house: Node3D
var player
var npcs=[]
var anger=0.0
var chaos=0
var started=false
var menu:CanvasLayer
var hud:CanvasLayer
var msg=""
var msg_time=0.0
var caught=false
var settings_config=ConfigFile.new()
var master_volume=0.8
var music_volume=0.72
var camera_sensitivity=1.0
var anger_decay_delay=0.0
var hide_overlay:ColorRect
const ANGER_DECAY:=0.65
const ANGER_DECAY_DELAY:=12.0
const NOISE_MEMORY_SECONDS:=18.0
const LAST_SEEN_MEMORY_SECONDS:=12.0
var activity_schedule := 28.0
var cleaning_task_active := false
var cleaning_task_done := 0
var cleaning_task_total := 3
var slingshot_ammo := 3

func _ready():
 randomize()
 _load_user_settings()
 build_house()
 # Wait until imported house colliders (including StairRamp-colonly) are in the
 # physics/navigation servers before baking the navmesh. Baking too early left
 # NPCs and stair tests without a usable path between floors.
 await get_tree().process_frame
 await get_tree().physics_frame
 build_navigation()
 player=CharacterBody3D.new()
 player.set_script(PLAYER)
 player.look_sensitivity_scale=camera_sensitivity
 player.position=house_spawn("Spawn_player",0.85,Vector3(4.2,3.90,2.6))
 add_child(player)
 player.set_physics_process(false)
 spawn_npcs()
 build_hud()
 show_menu()
 if get_tree().get_meta("autostart",false):
  get_tree().remove_meta("autostart")
  start_game()

func build_house() -> void:
 var packed := load("res://models/environment/House.glb") as PackedScene
 if packed == null:
  push_error("House.glb is missing or failed to import.")
  return
 house = packed.instantiate() as Node3D
 if house == null:
  push_error("House.glb root is not a Node3D.")
  return
 house.name = "House"
 house.set_script(HOUSE_SCRIPT)
 house.connect("noise", Callable(self, "_on_house_noise"))
 house.connect("task_progress", Callable(self, "_on_cleaning_progress"))
 add_child(house)

func house_spawn(marker_name: String, body_offset: float, fallback: Vector3) -> Vector3:
 if house == null:
  return fallback
 var marker := house.get_node_or_null(marker_name) as Node3D
 if marker == null:
  push_warning("House marker is missing: " + marker_name)
  return fallback
 return marker.global_position + Vector3.UP * body_offset

func spawn_npcs() -> void:
 for spec in [
  ["Бабушка","Spawn_granny",Vector3(-4.0,0.91,0.9)],
  ["Дедушка","Spawn_grandpa",Vector3(-4.5,3.91,-2.5)],
  ["Дядя Саша","Spawn_uncle",Vector3(-5.5,3.91,-3.5)]
 ]:
  var n := CharacterBody3D.new()
  n.name = spec[0]
  n.set_script(NPC)
  n.position = house_spawn(spec[1],0.86,spec[2])
  add_child(n)
  n.set_physics_process(false)
  npcs.append(n)

func build_hud():
 hud=CanvasLayer.new()
 add_child(hud)
 var cross=Label.new()
 cross.text="+"
 cross.add_theme_font_size_override("font_size",24)
 cross.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
 cross.vertical_alignment=VERTICAL_ALIGNMENT_CENTER
 cross.set_anchors_preset(Control.PRESET_CENTER)
 cross.offset_left=-20
 cross.offset_right=20
 cross.offset_top=-20
 cross.offset_bottom=20
 cross.name="Crosshair"
 hud.add_child(cross)
 var status=Label.new()
 status.name="Status"
 status.position=Vector2(18,18)
 status.add_theme_font_size_override("font_size",19)
 hud.add_child(status)
 var ammo=Label.new()
 ammo.name="Ammo"
 ammo.position=Vector2(18,78)
 ammo.add_theme_font_size_override("font_size",18)
 hud.add_child(ammo)
 var message=Label.new()
 message.name="Message"
 message.position=Vector2(18,48)
 message.add_theme_font_size_override("font_size",20)
 hud.add_child(message)
 touch=Control.new()
 touch.set_script(TOUCH)
 touch.player=player
 touch.action_pressed.connect(interact_action)
 touch.hide_pressed.connect(toggle_hide)
 touch.slingshot_pressed.connect(use_slingshot)
 hud.add_child(touch)

func show_menu():
 if has_node("/root/AudioManager"):
  AudioManager.set_menu_active(true)
 hud.visible=false
 menu=CanvasLayer.new()
 menu.layer=10
 add_child(menu)

 var backdrop=ColorRect.new()
 backdrop.color=Color(0.012,0.014,0.018,0.90)
 backdrop.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
 menu.add_child(backdrop)

 var top_line=ColorRect.new()
 top_line.color=Color(0.46,0.22,0.15,0.8)
 top_line.anchor_left=0.12
 top_line.anchor_right=0.88
 top_line.anchor_top=0.22
 top_line.anchor_bottom=0.22
 top_line.offset_bottom=2
 menu.add_child(top_line)

 var center=CenterContainer.new()
 center.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
 center.anchor_left=0.12
 center.anchor_right=0.88
 center.anchor_top=0.10
 center.anchor_bottom=0.90
 menu.add_child(center)

 var stack=VBoxContainer.new()
 stack.custom_minimum_size=Vector2(470,420)
 stack.add_theme_constant_override("separation",18)
 stack.alignment=BoxContainer.ALIGNMENT_CENTER
 center.add_child(stack)

 var title=Label.new()
 title.text="АНТОН"
 title.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
 title.add_theme_font_size_override("font_size",64)
 title.add_theme_color_override("font_color",Color(0.83,0.72,0.62))
 title.add_theme_color_override("font_shadow_color",Color(0,0,0,0.9))
 title.add_theme_constant_override("shadow_offset_x",3)
 title.add_theme_constant_override("shadow_offset_y",4)
 stack.add_child(title)

 var subtitle=Label.new()
 subtitle.text="БАБУШКА И ДЕД"
 subtitle.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
 subtitle.add_theme_font_size_override("font_size",25)
 subtitle.add_theme_color_override("font_color",Color(0.72,0.66,0.59))
 stack.add_child(subtitle)

 var tagline=Label.new()
 tagline.text="В этом доме лучше вести себя тихо."
 tagline.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
 tagline.add_theme_font_size_override("font_size",16)
 tagline.add_theme_color_override("font_color",Color(0.58,0.56,0.53))
 stack.add_child(tagline)

 var spacer=Control.new()
 spacer.custom_minimum_size.y=12
 stack.add_child(spacer)

 var play=Button.new()
 play.text="ИГРАТЬ"
 play.custom_minimum_size=Vector2(360,62)
 play.add_theme_font_size_override("font_size",24)
 play.pressed.connect(start_game)
 stack.add_child(play)

 var settings=Button.new()
 settings.text="НАСТРОЙКИ"
 settings.custom_minimum_size=Vector2(360,54)
 settings.add_theme_font_size_override("font_size",19)
 settings.pressed.connect(show_settings)
 stack.add_child(settings)

 var exit=Button.new()
 exit.text="ВЫХОД"
 exit.custom_minimum_size=Vector2(360,48)
 exit.add_theme_font_size_override("font_size",17)
 exit.pressed.connect(func(): get_tree().quit())
 stack.add_child(exit)

 var footer=Label.new()
 footer.text="ANDROID • FIRST PERSON HORROR"
 footer.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
 footer.anchor_left=0.1
 footer.anchor_right=0.9
 footer.anchor_top=0.92
 footer.anchor_bottom=0.98
 footer.add_theme_font_size_override("font_size",12)
 footer.add_theme_color_override("font_color",Color(0.40,0.39,0.37))
 menu.add_child(footer)

func _load_user_settings():
 settings_config.load("user://settings.cfg")
 master_volume=float(settings_config.get_value("audio","master_volume",0.8))
 music_volume=float(settings_config.get_value("audio","music_volume",0.72))
 camera_sensitivity=float(settings_config.get_value("controls","camera_sensitivity",1.0))
 _apply_master_volume()

func _save_user_settings():
 settings_config.set_value("audio","master_volume",master_volume)
 settings_config.set_value("audio","music_volume",music_volume)
 settings_config.set_value("controls","camera_sensitivity",camera_sensitivity)
 settings_config.save("user://settings.cfg")

func _apply_master_volume():
 var bus=AudioServer.get_bus_index("Master")
 if bus>=0:
  AudioServer.set_bus_volume_db(bus,linear_to_db(max(master_volume,0.001)))
 if has_node("/root/AudioManager"):
  AudioManager.set_master_volume(master_volume)
  AudioManager.set_music_volume(music_volume)

func show_settings():
 var d=AcceptDialog.new()
 d.title="Настройки"
 d.size=Vector2i(560,330)
 var content=VBoxContainer.new()
 content.add_theme_constant_override("separation",14)
 content.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
 content.offset_left=22
 content.offset_top=18
 content.offset_right=-22
 content.offset_bottom=-54
 d.add_child(content)

 var audio_title=Label.new()
 audio_title.text="ГРОМКОСТЬ"
 content.add_child(audio_title)
 var audio_row=HBoxContainer.new()
 content.add_child(audio_row)
 var audio_label=Label.new()
 audio_label.text="Общая громкость"
 audio_label.custom_minimum_size.x=170
 audio_row.add_child(audio_label)
 var audio_slider=HSlider.new()
 audio_slider.min_value=0.0
 audio_slider.max_value=1.0
 audio_slider.step=0.05
 audio_slider.value=master_volume
 audio_slider.size_flags_horizontal=Control.SIZE_EXPAND_FILL
 audio_row.add_child(audio_slider)
 audio_slider.value_changed.connect(func(value):
  master_volume=value
  _apply_master_volume()
  _save_user_settings()
 )

 var music_row=HBoxContainer.new()
 content.add_child(music_row)
 var music_label=Label.new()
 music_label.text="Громкость музыки"
 music_label.custom_minimum_size.x=170
 music_row.add_child(music_label)
 var music_slider=HSlider.new()
 music_slider.min_value=0.0
 music_slider.max_value=1.0
 music_slider.step=0.05
 music_slider.value=music_volume
 music_slider.size_flags_horizontal=Control.SIZE_EXPAND_FILL
 music_row.add_child(music_slider)
 music_slider.value_changed.connect(func(value):
  music_volume=value
  if has_node("/root/AudioManager"):
   AudioManager.set_music_volume(music_volume)
  _save_user_settings()
 )

 var controls_title=Label.new()
 controls_title.text="УПРАВЛЕНИЕ"
 content.add_child(controls_title)
 var sensitivity_row=HBoxContainer.new()
 content.add_child(sensitivity_row)
 var sensitivity_label=Label.new()
 sensitivity_label.text="Чувствительность камеры"
 sensitivity_label.custom_minimum_size.x=170
 sensitivity_row.add_child(sensitivity_label)
 var sensitivity_slider=HSlider.new()
 sensitivity_slider.min_value=0.5
 sensitivity_slider.max_value=2.0
 sensitivity_slider.step=0.05
 sensitivity_slider.value=camera_sensitivity
 sensitivity_slider.size_flags_horizontal=Control.SIZE_EXPAND_FILL
 sensitivity_row.add_child(sensitivity_slider)
 sensitivity_slider.value_changed.connect(func(value):
  camera_sensitivity=value
  if is_instance_valid(player):
   player.look_sensitivity_scale=camera_sensitivity
  _save_user_settings()
 )

 var note=Label.new()
 note.text="Настройки сохраняются автоматически."
 content.add_child(note)
 add_child(d)
 d.confirmed.connect(d.queue_free)
 d.canceled.connect(d.queue_free)
 d.popup_centered()

func start_game():
 menu.queue_free()
 hud.visible=true
 started=true
 if has_node("/root/AudioManager"):
  AudioManager.set_menu_active(false)
 player.set_physics_process(true)
 for n in npcs:
  n.set_physics_process(true)
 if not OS.has_feature("mobile"):
  Input.mouse_mode=Input.MOUSE_MODE_CAPTURED
 say("Антон, только ничего не натвори...",3)

func say(t,tm=2.5):
 msg=t
 msg_time=tm

func interact_action() -> void:
 if not started or caught or player.hidden:
  return
 var cam := player.get_node("Head/Camera3D") as Camera3D
 var query := PhysicsRayQueryParameters3D.create(
  cam.global_position,
  cam.global_position - cam.global_transform.basis.z * 3.2
 )
 query.exclude = [player.get_rid()]
 var hit := get_world_3d().direct_space_state.intersect_ray(query)
 if hit.is_empty():
  return
 if house != null:
  if cleaning_task_active and house.call("clean_from_collider",hit.collider):
   return
  house.call("break_from_collider",hit.collider)

func use_slingshot() -> void:
 if not started or caught or player.hidden:
  return
 if slingshot_ammo <= 0:
  say("Камни закончились.", 2.0)
  return
 slingshot_ammo -= 1
 var cam := player.get_node("Head/Camera3D") as Camera3D
 var origin := cam.global_position
 var destination := origin - cam.global_transform.basis.z * 16.0
 var query := PhysicsRayQueryParameters3D.create(origin, destination)
 query.exclude = [player.get_rid()]
 var hit := get_world_3d().direct_space_state.intersect_ray(query)
 var impact: Vector3 = hit.position if not hit.is_empty() else destination
 var stone := MeshInstance3D.new()
 var sphere := SphereMesh.new()
 sphere.radius = 0.055
 sphere.height = 0.11
 stone.mesh = sphere
 var material := StandardMaterial3D.new()
 material.albedo_color = Color(0.22, 0.19, 0.15)
 stone.material_override = material
 add_child(stone)
 stone.global_position = origin
 var flight := create_tween()
 flight.tween_property(stone, "global_position", impact, 0.22)
 flight.tween_callback(stone.queue_free)
 if not hit.is_empty():
  for npc in npcs:
   if npc.is_granny and (hit.collider == npc or npc.is_ancestor_of(hit.collider)):
    npc.stun(4.0)
    say("Попал бабке по лбу! Она оглушена на 4 секунды.", 3.0)
    return
 say("Камень улетел. Осталось камней: %d" % slingshot_ammo, 2.0)

func toggle_hide() -> void:
 if not started or caught:
  return
 if player.hidden:
  player.leave_hide()
  if hide_overlay != null:
   hide_overlay.get_parent().remove_child(hide_overlay)
   hide_overlay.free()
   hide_overlay=null
  say("Ты выбрался из укрытия.")
  return
 if house != null:
  var spots: Array = house.get("hide_spots")
  for spot in spots:
   if spot is Node3D and player.global_position.distance_to(spot.global_position) < 1.9:
    player.enter_hide(spot)
    _show_hide_overlay()
    say("Антон затаился. Не шуми...")
    return
 say("Подойди к шкафу, кровати или другому укрытию.")

func _show_hide_overlay() -> void:
 if hide_overlay != null:
  hide_overlay.queue_free()
 hide_overlay=ColorRect.new()
 hide_overlay.name="HideOverlay"
 hide_overlay.color=Color(0.015,0.015,0.02,0.14)
 hide_overlay.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
 hide_overlay.mouse_filter=Control.MOUSE_FILTER_IGNORE
 hud.add_child(hide_overlay)
 var top_slit=ColorRect.new()
 top_slit.color=Color(0.005,0.005,0.008,0.72)
 top_slit.anchor_right=1.0
 top_slit.anchor_bottom=0.20
 hide_overlay.add_child(top_slit)
 var bottom_slit=ColorRect.new()
 bottom_slit.color=Color(0.005,0.005,0.008,0.72)
 bottom_slit.anchor_top=0.80
 bottom_slit.anchor_right=1.0
 bottom_slit.anchor_bottom=1.0
 hide_overlay.add_child(bottom_slit)
 var left_slit=ColorRect.new()
 left_slit.color=Color(0.005,0.005,0.008,0.48)
 left_slit.anchor_right=0.06
 left_slit.anchor_bottom=1.0
 hide_overlay.add_child(left_slit)
 var right_slit=ColorRect.new()
 right_slit.color=Color(0.005,0.005,0.008,0.48)
 right_slit.anchor_left=0.94
 right_slit.anchor_right=1.0
 right_slit.anchor_bottom=1.0
 hide_overlay.add_child(right_slit)
 var label=Label.new()
 label.text="В УКРЫТИИ"
 label.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
 label.vertical_alignment=VERTICAL_ALIGNMENT_BOTTOM
 label.position=Vector2(0, -70)
 label.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
 label.add_theme_font_size_override("font_size",18)
 label.add_theme_color_override("font_color",Color(0.78,0.74,0.68))
 hide_overlay.add_child(label)

func _on_house_noise(_where: Vector3, item_name: String) -> void:
 chaos += 1
 if chaos >= 3:
  for n in npcs:
   if n.is_uncle and not n.uncle_active:
    n.activate_uncle(_where)
    _assign_uncle_task()
    say("Дядя Саша: За бардак будешь отрабатывать!",4.0)
 anger = minf(100.0,anger + 35.0)
 anger_decay_delay = ANGER_DECAY_DELAY
 for n in npcs:
  n.anger = anger
  n.set_investigation(_where, NOISE_MEMORY_SECONDS)
 var nearest_npc: CharacterBody3D
 var nearest_distance:=INF
 for n in npcs:
  var distance:float=n.global_position.distance_to(_where)
  if distance<nearest_distance:
   nearest_npc=n
   nearest_distance=distance
 if has_node("/root/AudioManager"):
  if item_name.contains("vase") or item_name.contains("glass") or item_name.contains("pot"):
   AudioManager.play_sfx("break_glass")
  else:
   AudioManager.play_sfx("break_prop")
 if nearest_npc != null and nearest_npc.bark_cooldown <= 0.0:
  npc_bark(nearest_npc, "noise")
  nearest_npc.bark_cooldown=8.0
 else:
  say("Шум привлёк бабушку и деда!",3.0)

func _unhandled_input(event):
 if not started or caught:
  return
 if event is InputEventKey and event.pressed and not event.echo:
  if event.keycode==KEY_E:
   interact_action()
  elif event.keycode==KEY_H:
   toggle_hide()
  elif event.keycode==KEY_F:
   use_slingshot()

func _process(d):
 if not started: return
 activity_schedule -= d
 if activity_schedule <= 0.0:
  _schedule_family_activity()
  activity_schedule = randf_range(24.0, 42.0)
 msg_time-=d
 if anger_decay_delay > 0.0:
  anger_decay_delay=maxf(0.0,anger_decay_delay-d)
 elif anger>0.0:
  anger=maxf(0.0,anger-ANGER_DECAY*d)
 hud.get_node("Message").text=msg if msg_time>0 else ""
 hud.get_node("Ammo").text="Рогатка: %d" % slingshot_ammo
 hud.get_node("Status").text="Раздражение: %d%%  |  Беспорядок: %d%s" %[int(anger),chaos,("  |  Уборка: %d/%d" %[cleaning_task_done,cleaning_task_total]) if cleaning_task_active else ""]
 var chase_active:=false
 for n in npcs:
  n.anger=anger
  n.investigation_timer=maxf(0.0,n.investigation_timer-d)
  if n.is_uncle and not n.uncle_active:
   continue
  if n.stun_timer > 0.0:
   n.target = null
   continue
  var was_chasing:bool=n.target != null and is_instance_valid(n.target)
  var sees_player:bool=anger>=25.0 and not player.hidden and _can_see_player(n)
  if sees_player:
   if not was_chasing and n.bark_cooldown<=0.0:
    npc_bark(n,"spot")
    n.bark_cooldown=8.0
   n.set_investigation(player.global_position,LAST_SEEN_MEMORY_SECONDS)
   n.target=player
  else:
   if was_chasing:
    n.set_investigation(player.global_position,LAST_SEEN_MEMORY_SECONDS)
   n.target=null
  chase_active=chase_active or n.target != null
  if n.anger >= 25.0 and n.global_position.distance_to(player.global_position)<1.15 and not player.hidden and not caught and _can_see_player(n):
   caught=true
   Input.mouse_mode=Input.MOUSE_MODE_VISIBLE
   player.set_physics_process(false)
   if has_node("/root/AudioManager"):
    AudioManager.play_sfx("creak")
   _show_caught_overlay()
   break
 if has_node("/root/AudioManager"):
  AudioManager.set_chase_active(chase_active and not caught)

func _schedule_family_activity() -> void:
 if anger >= 25.0 or caught:
  return
 var family: Array = []
 for n in npcs:
  if not n.is_uncle and n.target == null and n.investigation_timer <= 0.0 and n.activity_kind.is_empty():
   family.append(n)
 if family.is_empty():
  return
 var npc: CharacterBody3D = family.pick_random()
 if npc.is_granny and randf() < 0.45:
  npc.start_activity("baking", Vector3(-4.2, 0.86, 2.3), randf_range(12.0, 19.0))
  say("Бабушка пошла лепить пирожки на кухню.", 3.0)
 else:
  var bed_point := Vector3(-5.9 if npc.is_granny else -5.3, 3.86, 1.6)
  npc.start_activity("sleeping", bed_point, randf_range(14.0, 24.0))
  say("Бабушка пошла спать." if npc.is_granny else "Дедушка пошёл спать.", 3.0)


func _assign_uncle_task() -> void:
 if house == null or cleaning_task_active:
  return
 cleaning_task_active = true
 cleaning_task_done = 0
 house.call("create_cleaning_task")
 say("ЗАДАНИЕ ДЯДИ САШИ: вымой три грязных пятна. Подойди и нажми E.", 6.0)

func _on_cleaning_progress(done: int, total: int) -> void:
 cleaning_task_done = done
 cleaning_task_total = total
 if done >= total:
  cleaning_task_active = false
  anger = maxf(0.0, anger - 30.0)
  anger_decay_delay = 0.0
  say("Дядя Саша: Ладно, на этот раз свободен. Полы чистые!", 5.0)
 else:
  say("Уборка: %d/%d" % [done, total], 2.5)

func npc_bark(npc: CharacterBody3D, cue: String) -> void:
 var lines: Array
 if npc.is_uncle:
  lines=["Дядя Саша: Так, дружок, пора за работу!","Дядя Саша: Полы сами себя не помоют!","Дядя Саша: Сначала порядок, потом гуляй!"]
 elif npc.is_granny:
  lines=["Бабушка: Антон, я слышала шум!","Бабушка: Ну-ка выходи!","Бабушка: Я тебя найду!"] if cue=="noise" else ["Бабушка: Антон! Я тебя вижу!","Бабушка: Стой, проказник!","Бабушка: Не убегай от меня!"]
 else:
  lines=["Дедушка: Что там грохнуло?","Дедушка: Кто-то ходит по дому...","Дедушка: Сейчас проверю!"] if cue=="noise" else ["Дедушка: Стой на месте!","Дедушка: Попался, Антон!","Дедушка: От меня не уйдёшь!"]
 say(lines.pick_random(),3.0)

func _can_see_player(npc: CharacterBody3D) -> bool:
 var origin := npc.global_position + Vector3.UP * 1.25
 var destination: Vector3 = player.global_position + Vector3.UP * 0.65
 var query := PhysicsRayQueryParameters3D.create(origin, destination)
 query.exclude = [npc.get_rid(), player.get_rid()]
 query.collide_with_areas = false
 var hit := get_world_3d().direct_space_state.intersect_ray(query)
 return hit.is_empty()

func _show_caught_overlay() -> void:
 for n in npcs:
  n.set_physics_process(false)
  if n.has_method("play_catch"):
   n.play_catch()
 touch.release_all()
 touch.visible=false
 var overlay=ColorRect.new()
 overlay.name="CaughtOverlay"
 overlay.color=Color(0.02,0.01,0.01,.94)
 overlay.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
 overlay.mouse_filter=Control.MOUSE_FILTER_STOP
 hud.add_child(overlay)
 var center=CenterContainer.new()
 center.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
 overlay.add_child(center)
 var stack=VBoxContainer.new()
 stack.add_theme_constant_override("separation",20)
 center.add_child(stack)
 var label=Label.new()
 label.text="ПОПАЛСЯ!\nАнтон, разговор будет долгим..."
 label.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
 label.add_theme_font_size_override("font_size",32)
 stack.add_child(label)
 for spec in [["Restart","НАЧАТЬ ЗАНОВО",restart_game],["MainMenu","В ГЛАВНОЕ МЕНЮ",return_to_menu]]:
  var b=Button.new()
  b.name=spec[0]
  b.text=spec[1]
  b.custom_minimum_size=Vector2(320,58)
  b.add_theme_font_size_override("font_size",22)
  b.pressed.connect(spec[2])
  stack.add_child(b)

func restart_game():
 get_tree().set_meta("autostart",true)
 get_tree().reload_current_scene()

func return_to_menu():
 get_tree().reload_current_scene()

func build_navigation():
 var nm=NavigationMesh.new()
 nm.geometry_parsed_geometry_type=NavigationMesh.PARSED_GEOMETRY_STATIC_COLLIDERS
 nm.cell_size=.1
 nm.cell_height=.05
 nm.agent_radius=.35
 nm.agent_height=1.75
 # Stair steps are ~0.15m; allow a little more climb and steeper slope so the
 # StairRamp-colonly and residual step colliders both remain walkable.
 nm.agent_max_climb=.35
 nm.agent_max_slope=55.0
 var source=NavigationMeshSourceGeometryData3D.new()
 NavigationServer3D.parse_source_geometry_data(nm,source,self)
 NavigationServer3D.bake_from_source_geometry_data(nm,source)
 var map=get_world_3d().navigation_map
 NavigationServer3D.map_set_cell_size(map,nm.cell_size)
 NavigationServer3D.map_set_cell_height(map,nm.cell_height)
 var region=NavigationRegion3D.new()
 region.name="Navigation"
 region.navigation_mesh=nm
 add_child(region)
