extends Node3D
## Runtime support for the imported House.glb.
## Break_* nodes are interactable noise sources; Hide_* nodes are hiding markers.

signal noise(where: Vector3, item_name: String)
signal task_progress(done: int, total: int)
var cleaning_spots: Array[Node3D] = []

var breakables: Array[Node3D] = []
var hide_spots: Array[Node3D] = []
var puddle: Node3D

func _ready() -> void:
 for child in get_children():
  var node := child as Node3D
  if node == null:
   continue
  if node.name.begins_with("Break_"):
   breakables.append(node)
   _add_breakable_collision(node)
  elif node.name.begins_with("Hide_"):
   hide_spots.append(node)
  elif node.name.begins_with("Light_"):
   var lamp := OmniLight3D.new()
   lamp.name = "RuntimeLight"
   lamp.light_color = Color(1.0, 0.78, 0.52)
   lamp.light_energy = 0.9
   lamp.omni_range = 5.2
   lamp.shadow_enabled = false
   node.add_child(lamp)
  elif node.name == "SoupPuddle":
   puddle = node
   puddle.visible = false

func _add_breakable_collision(item: Node3D) -> void:
 var mesh_instance := item as MeshInstance3D
 if mesh_instance == null or mesh_instance.mesh == null:
  return
 var body := StaticBody3D.new()
 body.name = "BreakableBody"
 body.collision_layer = 1
 body.collision_mask = 1
 var collision := CollisionShape3D.new()
 collision.name = "BreakableCollision"
 collision.shape = mesh_instance.mesh.create_convex_shape()
 if collision.shape == null:
  body.free()
  return
 body.add_child(collision)
 item.add_child(body)

## Finds a Break_* ancestor from a raycast collider and tips that object.
func break_from_collider(collider: Object) -> bool:
 var node := collider as Node
 while node != null and node != self:
  if node is Node3D and node.name.begins_with("Break_"):
   return break_item(node as Node3D)
  node = node.get_parent()
 return false

func break_item(item: Node3D) -> bool:
 if not breakables.has(item):
  return false
 breakables.erase(item)
 var where := item.global_position
 var body := item.get_node_or_null("BreakableBody")
 if body != null:
  body.queue_free()
 if item.name == "Break_soup_pot":
  if puddle != null:
   puddle.visible = true
  _tip(item, item.position + Vector3(0.3, -0.05, 0.0))
 else:
  var floor_y := 3.02 if item.position.y >= 3.0 else 0.02
  _tip(item, Vector3(item.position.x, floor_y + 0.08, item.position.z))
 noise.emit(where, item.name)
 return true

func _tip(item: Node3D, target: Vector3) -> void:
 var tween := create_tween().set_parallel(true)
 tween.tween_property(item, "position", target, 0.35).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
 tween.tween_property(item, "rotation:z", -PI / 2.0, 0.35)

func create_cleaning_task() -> void:
 clear_cleaning_task()
 var positions := [Vector3(-4.2, 0.02, 2.3), Vector3(0.0, 0.02, 1.8), Vector3(4.5, 0.02, 2.0)]
 for i in range(positions.size()):
  var spot := Node3D.new()
  spot.name = "CleaningSpot_%d" % i
  spot.position = positions[i]
  add_child(spot)
  var body := StaticBody3D.new()
  body.name = "CleaningTarget"
  var collision := CollisionShape3D.new()
  var sphere := SphereShape3D.new()
  sphere.radius = 0.24
  collision.shape = sphere
  collision.position.y = 0.12
  body.add_child(collision)
  spot.add_child(body)
  var stain := MeshInstance3D.new()
  var mesh := CylinderMesh.new()
  mesh.top_radius = 0.25
  mesh.bottom_radius = 0.29
  mesh.height = 0.012
  stain.mesh = mesh
  stain.position.y = 0.015
  var material := StandardMaterial3D.new()
  material.albedo_color = Color(0.16, 0.12, 0.08, 0.78)
  material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
  material.roughness = 1.0
  stain.material_override = material
  spot.add_child(stain)
  cleaning_spots.append(spot)
 task_progress.emit(0, cleaning_spots.size())

func clear_cleaning_task() -> void:
 for spot in cleaning_spots:
  if is_instance_valid(spot):
   spot.queue_free()
 cleaning_spots.clear()

func clean_from_collider(collider: Object) -> bool:
 var node := collider as Node
 while node != null and node != self:
  if node is Node3D and node.name.begins_with("CleaningSpot_"):
   cleaning_spots.erase(node as Node3D)
   node.queue_free()
   task_progress.emit(3 - cleaning_spots.size(), 3)
   return true
  node = node.get_parent()
 return false
