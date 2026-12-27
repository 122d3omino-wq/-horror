extends CharacterBody3D

const GRANNY_MODEL := "res://models/characters/granny/Granny.glb"
const GRANDPA_MODEL := "res://models/characters/grandpa/Grandpa.glb"
const UNCLE_MODEL := "res://models/characters/uncle/Uncle.glb"

var anger := 0.0
var target: Node3D
var home := Vector3.ZERO
var wander := Vector3.ZERO
var wait := 2.0
var walk_time := 0.0
var visual_root: Node3D
var animation_player: AnimationPlayer
var model_loaded := false
var is_granny := false
var is_uncle := false
var uncle_active := false
var activity_kind := ""
var activity_goal := Vector3.ZERO
var activity_timer := 0.0
var stun_timer := 0.0
var current_animation := ""
const HALF_HEIGHT := 0.86
var path := PackedVector3Array()
var path_index := 0
var repath := 0.0
var stuck_timer := 0.0
var stuck_from := Vector3.ZERO
var investigation_point := Vector3.ZERO
var investigation_destination := Vector3.ZERO
var investigation_timer := 0.0
var investigation_search_wait := 0.0
var bark_cooldown := 0.0

# Kept only as a temporary compatibility fallback while the supplied binary assets
# are transferred into the repository. When the exact model files exist, this path
# is never built or displayed.
var fallback_left_leg: Node3D
var fallback_right_leg: Node3D
var fallback_left_arm: Node3D
var fallback_right_arm: Node3D

func _ready() -> void:
 home = global_position
 is_granny = name == "Бабушка"
 is_uncle = name == "Дядя Саша"
 uncle_active = not is_uncle
 floor_snap_length = 0.3
 stuck_from = home
 wander = _feet(home)
 _create_collision()
 _load_character_model()
 if not model_loaded:
  _build_fallback_character()
 wait = randf_range(1,2)

func _create_collision() -> void:
 var collision := CollisionShape3D.new()
 collision.name = "CharacterCollision"
 var capsule := CapsuleShape3D.new()
 capsule.radius = 0.34
 capsule.height = 1.72
 collision.shape = capsule
 add_child(collision)

func _load_character_model() -> void:
 var model_path := GRANNY_MODEL if is_granny else (UNCLE_MODEL if is_uncle else GRANDPA_MODEL)
 if not ResourceLoader.exists(model_path):
  push_warning("Character model is not in the project yet: " + model_path)
  return
 var packed := load(model_path) as PackedScene
 if packed == null:
  push_error("Could not import character model: " + model_path)
  return
 visual_root = Node3D.new()
 visual_root.name = "CharacterVisual"
 visual_root.position.y = -HALF_HEIGHT
 add_child(visual_root)
 var model := packed.instantiate()
 model.name = "ImportedCharacter"
 visual_root.add_child(model)
 # Both supplied GLBs contain embedded materials and full humanoid rigs.
 # Their local forward axis is +Z; rotate to Godot CharacterBody3D forward (-Z).
 model.rotation_degrees.y = 180.0
 _fit_model_to_capsule(model, 1.78 if is_granny else 1.84 if is_uncle else 1.88)
 _find_animation_player(model)
 if animation_player:
  _play_best_animation(["idle", "stand", "breath"])
 model_loaded = true

func _fit_model_to_capsule(model: Node3D, target_height: float) -> void:
 var inverse := model.global_transform.affine_inverse()
 var bounds := AABB()
 var found := false
 var stack: Array[Node] = [model]
 while not stack.is_empty():
  var node: Node = stack.pop_back()
  if node is MeshInstance3D:
   var mesh_node := node as MeshInstance3D
   if mesh_node.mesh:
    var local_box := mesh_node.get_aabb()
    var to_model := inverse * mesh_node.global_transform
    for ix in [0,1]:
     for iy in [0,1]:
      for iz in [0,1]:
       var corner := local_box.position + Vector3(local_box.size.x*ix,local_box.size.y*iy,local_box.size.z*iz)
       var point := to_model * corner
       if not found:
        bounds = AABB(point,Vector3.ZERO)
        found = true
       else:
        bounds = bounds.expand(point)
  for child in node.get_children():
   stack.append(child)
 if not found or bounds.size.y <= 0.001:
  model.scale = Vector3.ONE
  return
 var uniform_scale := target_height / bounds.size.y
 model.scale = Vector3.ONE * uniform_scale
 # Feet to y=0 and centred on the capsule, honouring the model's rotation.
 var anchor := bounds.get_center()
 anchor.y = bounds.position.y
 model.position = -(model.basis * anchor)

func _find_animation_player(root: Node) -> void:
 if root is AnimationPlayer and animation_player == null:
  animation_player = root as AnimationPlayer
 for child in root.get_children():
  _find_animation_player(child)

func _build_fallback_character() -> void:
 visual_root = Node3D.new()
 visual_root.name = "TemporaryFallbackCharacter"
 visual_root.position.y = 0.33 - HALF_HEIGHT # lowest leg point is y=-0.33
 add_child(visual_root)
 var skin := _character_material(Color(0.67,0.49,0.39),0.94)
 var dark_skin := _character_material(Color(0.43,0.30,0.25),0.98)
 var cloth := _character_material(Color(0.72,0.68,0.57) if is_granny else Color(0.30,0.31,0.30),0.98)
 var trim := _character_material(Color(0.23,0.15,0.12),0.98)
 var trousers := _character_material(Color(0.16,0.15,0.14),0.98)
 var hair_material := _character_material(Color(0.70,0.68,0.62) if is_granny else Color(0.39,0.34,0.29),0.96)
 var torso := _make_character_mesh(CapsuleMesh.new(),Vector3(0,0.78,0),cloth)
 torso.scale = Vector3(1.0,1.0,0.82) if is_granny else Vector3(1.30,1.0,1.08)
 var head := SphereMesh.new()
 head.radius = 0.255
 head.height = 0.51
 _make_character_mesh(head,Vector3(0,1.52,0),skin)
 # Facial planes: nose, ears, brows and a dark mouth give the fallback a readable face.
 var nose := SphereMesh.new()
 nose.radius = 0.065
 nose.height = 0.14
 var nose_node := _make_character_mesh(nose,Vector3(0,1.48,-0.235),dark_skin)
 nose_node.scale = Vector3(0.75,1.2,0.85)
 for side in [-1.0,1.0]:
  var ear := SphereMesh.new()
  ear.radius = 0.075
  ear.height = 0.13
  _make_character_mesh(ear,Vector3(side*0.245,1.52,0),skin)
  var eye := SphereMesh.new()
  eye.radius = 0.034
  eye.height = 0.055
  _make_character_mesh(eye,Vector3(side*0.095,1.56,-0.205),_character_material(Color(0.055,0.045,0.04),0.4))
  var brow := SphereMesh.new()
  brow.radius = 0.065
  brow.height = 0.045
  var brow_node := _make_character_mesh(brow,Vector3(side*0.095,1.62,-0.205),trim)
  brow_node.scale = Vector3(1.5,0.55,0.65)
 # Grey swept-back bun for Grandma; bald crown and moustache for Grandpa.
 var hair := SphereMesh.new()
 hair.radius = 0.27 if is_granny else 0.25
 hair.height = 0.25 if is_granny else 0.20
 _make_character_mesh(hair,Vector3(0,1.70,0.015),hair_material)
 if is_granny:
  var bun := SphereMesh.new()
  bun.radius = 0.16
  bun.height = 0.22
  var bun_node := _make_character_mesh(bun,Vector3(0,1.69,0.23),hair_material)
  bun_node.scale = Vector3(1.0,1.0,0.9)
  # A modest apron panel over the dress.
  var apron := BoxMesh.new()
  apron.size = Vector3(0.48,0.66,0.055)
  _make_character_mesh(apron,Vector3(0,0.82,-0.29),_character_material(Color(0.82,0.78,0.68),0.98))
  for side in [-1.0,1.0]:
   var sleeve := SphereMesh.new()
   sleeve.radius = 0.16
   sleeve.height = 0.36
   var sleeve_node := _make_character_mesh(sleeve,Vector3(side*0.34,1.02,0),cloth)
   sleeve_node.rotation.z = side*0.35
 else:
  # Grandpa's heavy belly, suspenders and thick moustache.
  var belly := SphereMesh.new()
  belly.radius = 0.40
  belly.height = 0.66
  var belly_node := _make_character_mesh(belly,Vector3(0,0.83,-0.06),cloth)
  belly_node.scale = Vector3(1.10,1.0,0.95)
  for side in [-1.0,1.0]:
   var suspender := BoxMesh.new()
   suspender.size = Vector3(0.085,0.70,0.055)
   var strap := _make_character_mesh(suspender,Vector3(side*0.22,0.88,-0.30),trim)
   strap.rotation.z = side*0.16
   var moustache := SphereMesh.new()
   moustache.radius = 0.095
   moustache.height = 0.075
   var moustache_node := _make_character_mesh(moustache,Vector3(side*0.07,1.43,-0.245),trim)
   moustache_node.scale = Vector3(1.25,0.7,0.65)
 # Limbs retain simple pivots for the temporary fallback walk cycle.
 fallback_left_arm = _make_fallback_limb(Vector3(-0.48,1.02,0),Color(0.46,0.34,0.28))
 fallback_right_arm = _make_fallback_limb(Vector3(0.48,1.02,0),Color(0.46,0.34,0.28))
 fallback_left_leg = _make_fallback_limb(Vector3(-0.20,0.28,0),Color(0.16,0.15,0.14))
 fallback_right_leg = _make_fallback_limb(Vector3(0.20,0.28,0),Color(0.16,0.15,0.14))
 if is_granny:
  var skirt := CylinderMesh.new()
  skirt.top_radius = 0.27
  skirt.bottom_radius = 0.43
  skirt.height = 0.58
  _make_character_mesh(skirt,Vector3(0,0.48,0),cloth)
 else:
  var belt := BoxMesh.new()
  belt.size = Vector3(0.72,0.10,0.48)
  _make_character_mesh(belt,Vector3(0,0.48,0),trim)

func _character_material(color: Color, roughness: float) -> StandardMaterial3D:
 var material := StandardMaterial3D.new()
 material.albedo_color = color
 material.roughness = roughness
 return material

func _make_character_mesh(mesh: Mesh, position: Vector3, material: Material) -> MeshInstance3D:
 var instance := MeshInstance3D.new()
 instance.mesh = mesh
 instance.position = position
 instance.material_override = material
 visual_root.add_child(instance)
 return instance

func _play_best_animation(preferred: Array[String]) -> void:
 if animation_player == null:
  return
 var names := animation_player.get_animation_list()
 var selected := ""
 for hint in preferred:
  for animation_name in names:
   if animation_name.to_lower().contains(hint):
    selected = animation_name
    break
  if not selected.is_empty():
   break
 if selected.is_empty() and not names.is_empty():
  selected = names[0]
 if selected.is_empty():
  return
 if selected != current_animation or not animation_player.is_playing():
  current_animation = selected
  animation_player.play(selected)

func play_catch() -> void:
 if animation_player == null:
  return
 for animation_name in animation_player.get_animation_list():
  if animation_name.to_lower().contains("catch"):
   var clip := animation_player.get_animation(animation_name)
   clip.loop_mode = Animation.LOOP_NONE
   current_animation = animation_name
   animation_player.speed_scale = 1.0
   animation_player.play(animation_name)
   return

func _make_fallback_limb(position: Vector3, color: Color) -> Node3D:
 var pivot := Node3D.new()
 pivot.position = position
 visual_root.add_child(pivot)
 var mesh := MeshInstance3D.new()
 var capsule := CapsuleMesh.new()
 capsule.radius = 0.115
 capsule.height = 0.72
 mesh.mesh = capsule
 mesh.position.y = -0.25
 var material := StandardMaterial3D.new()
 material.albedo_color = color
 mesh.material_override = material
 pivot.add_child(mesh)
 return pivot

func _feet(point: Vector3) -> Vector3:
 return point - Vector3(0, HALF_HEIGHT, 0)

func _flat(v: Vector3) -> float:
 return Vector2(v.x, v.z).length()

func _path_to(goal: Vector3) -> PackedVector3Array:
 return NavigationServer3D.map_get_path(get_world_3d().navigation_map, _feet(global_position), goal, true)

func _wander() -> void:
 for attempt in range(8):
  var candidate := _feet(home) + Vector3(randf_range(-2.5,2.5),0,randf_range(-2.5,2.5))
  var found := _path_to(candidate)
  # Accept only points that are really reachable on the same floor.
  if found.size() > 1 and _flat(found[-1]-candidate) < 0.5 and absf(found[-1].y-candidate.y) < 0.4:
   wander = found[-1]
   break
 wait = randf_range(2,4)
 repath = 0.0

func activate_uncle(point: Vector3) -> void:
 uncle_active = true
 anger = maxf(anger, 25.0)
 set_investigation(point, 8.0)

func start_activity(kind: String, point: Vector3, duration: float) -> void:
 activity_kind = kind
 activity_goal = point
 activity_timer = duration
 target = null
 investigation_timer = 0.0
 repath = 0.0

func set_investigation(point: Vector3, duration: float) -> void:
 investigation_point = point
 investigation_destination = point
 investigation_timer = duration
 investigation_search_wait = randf_range(0.8, 1.6)

func _choose_search_destination() -> void:
 for attempt in range(8):
  var candidate := _feet(investigation_point) + Vector3(randf_range(-1.7,1.7),0,randf_range(-1.7,1.7))
  var found := _path_to(candidate)
  if found.size() > 1 and _flat(found[-1]-candidate) < 0.7:
   investigation_destination = found[-1] + Vector3.UP * HALF_HEIGHT
   return
 investigation_destination = investigation_point

func stun(duration: float) -> void:
 stun_timer = maxf(stun_timer, duration)
 target = null
 activity_kind = ""
 velocity = Vector3.ZERO

func _physics_process(delta: float) -> void:
 bark_cooldown = maxf(0.0, bark_cooldown-delta)
 if stun_timer > 0.0:
  stun_timer = maxf(0.0, stun_timer-delta)
  velocity = Vector3.ZERO
  if model_loaded:
   _play_best_animation(["idle", "stand"])
  move_and_slide()
  return
 var chasing: bool = target != null and is_instance_valid(target) and anger >= 25.0 and not target.get("hidden") and (not is_uncle or uncle_active)
 if chasing and not activity_kind.is_empty():
  activity_kind = ""
  activity_timer = 0.0
 if not chasing and not activity_kind.is_empty():
  activity_timer -= delta
  if activity_timer <= 0.0:
   activity_kind = ""
   repath = 0.0
 var investigating: bool = not chasing and investigation_timer > 0.0
 var goal: Vector3 = _feet(target.global_position) if chasing else (_feet(investigation_destination) if investigating else (_feet(activity_goal) if not activity_kind.is_empty() else wander))
 repath -= delta
 if repath <= 0.0:
  path = _path_to(goal)
  path_index = 0
  repath = 0.25 if chasing else 1.0
 while path_index < path.size() and _flat(path[path_index]-global_position) < 0.2:
  path_index += 1
 var away := _flat(goal-global_position) > 0.45 or absf(goal.y-_feet(global_position).y) > 1.0
 var moving := away and path_index < path.size()
 var speed := 2.9 if chasing else 0.9
 if not activity_kind.is_empty():
  speed = 0.75
 if moving:
  var direction := path[path_index] - global_position
  direction.y = 0.0
  direction = direction.normalized()
  velocity.x = direction.x * speed
  velocity.z = direction.z * speed
  look_at(global_position + direction, Vector3.UP)
  walk_time += delta * (10.0 if chasing else 5.0)
 else:
  velocity.x = move_toward(velocity.x,0.0,5.0*delta)
  velocity.z = move_toward(velocity.z,0.0,5.0*delta)
 if investigating and not moving:
  investigation_search_wait -= delta
  if investigation_search_wait <= 0.0:
   _choose_search_destination()
   investigation_search_wait = randf_range(0.8, 1.6)
 if not chasing and not investigating and not moving:
  wait -= delta
  if wait <= 0.0:
   _wander()
 stuck_timer += delta
 if stuck_timer >= 1.0:
  if moving and global_position.distance_to(stuck_from) < 0.2:
   repath = 0.0
   if not chasing:
    _wander()
  stuck_timer = 0.0
  stuck_from = global_position
 if model_loaded and animation_player:
  if chasing:
   _play_best_animation(["run", "sprint", "walk"])
   animation_player.speed_scale = 1.30
  elif moving:
   _play_best_animation(["walk", "move"])
   animation_player.speed_scale = 0.92
  else:
   _play_best_animation(["search", "idle", "stand", "breath"] if is_uncle and investigating else ["idle", "stand", "breath"])
   animation_player.speed_scale = 1.0
 if not model_loaded:
  _animate_fallback(moving,delta)
 if not is_on_floor():
  velocity.y -= 18.0 * delta
 else:
  velocity.y = 0.0
 move_and_slide()

func _animate_fallback(moving: bool, delta: float) -> void:
 if fallback_left_leg == null:
  return
 var stride := sin(walk_time) * 0.45 if moving else 0.0
 fallback_left_leg.rotation.x = move_toward(fallback_left_leg.rotation.x,stride,delta*5.0)
 fallback_right_leg.rotation.x = move_toward(fallback_right_leg.rotation.x,-stride,delta*5.0)
 fallback_left_arm.rotation.x = move_toward(fallback_left_arm.rotation.x,-stride*0.75,delta*5.0)
 fallback_right_arm.rotation.x = move_toward(fallback_right_arm.rotation.x,stride*0.75,delta*5.0)
