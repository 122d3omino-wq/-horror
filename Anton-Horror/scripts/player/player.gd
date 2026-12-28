extends CharacterBody3D
var mobile_move={"forward":false,"back":false,"left":false,"right":false}
var mobile_sprint=false
var hidden=false
var hide_return_position:=Vector3.ZERO
var hide_return_rotation:=0.0
var hide_return_pitch:=0.0
var hide_return_fov:=78.0
var hide_yaw_center:=0.0
var pitch=0.0
var look_sensitivity_scale=1.0
var bob_time=0.0
func _ready():
 floor_snap_length=0.3
 var c=CollisionShape3D.new()
 var s=CapsuleShape3D.new()
 s.radius=0.32
 s.height=1.7
 c.shape=s
 add_child(c)
 var h=Node3D.new()
 h.name="Head"
 h.position.y=0.55
 add_child(h)
 var cam=Camera3D.new()
 cam.name="Camera3D"
 cam.current=true
 cam.fov=78
 cam.position.y=0.02
 h.add_child(cam)
func _unhandled_input(e):
 if e is InputEventMouseMotion and Input.mouse_mode==Input.MOUSE_MODE_CAPTURED:
  look(e.relative,0.0025)
 if e is InputEventKey and e.pressed and e.keycode==KEY_ESCAPE:
  Input.mouse_mode=Input.MOUSE_MODE_VISIBLE
func set_mobile_move(k,v): mobile_move[k]=v
func look(rel: Vector2, look_rate:float=0.004) -> void:
 rotate_y(-rel.x * look_rate * look_sensitivity_scale)
 if hidden:
  var yaw_offset=wrapf(rotation.y-hide_yaw_center,-PI,PI)
  rotation.y=hide_yaw_center+clampf(yaw_offset,-0.48,0.48)
  pitch=clampf(pitch-rel.y*0.004*look_sensitivity_scale,-0.38,0.38)
 else:
  pitch=clampf(pitch-rel.y*0.004*look_sensitivity_scale,-1.3,1.3)
 $Head.rotation.x=pitch
func enter_hide(spot: Node3D) -> void:
 if hidden:
  return
 hide_return_position=global_position
 hide_return_rotation=rotation.y
 hide_return_pitch=pitch
 hide_return_fov=$Head/Camera3D.fov
 hide_yaw_center=spot.global_rotation.y
 hidden=true
 var under_bed=spot.name.contains("under_bed")
 global_position=spot.global_position + Vector3.UP*(0.18 if under_bed else 0.85)
 rotation.y=hide_yaw_center
 velocity=Vector3.ZERO
 pitch=0.0
 $Head.position.y=0.22 if under_bed else 0.55
 $Head.rotation.x=0.0
 $Head/Camera3D.fov=62.0

func leave_hide() -> void:
 if not hidden:
  return
 hidden=false
 global_position=hide_return_position
 rotation.y=hide_return_rotation
 pitch=hide_return_pitch
 $Head.position.y=0.55
 $Head.rotation.x=hide_return_pitch
 $Head/Camera3D.fov=hide_return_fov
func _physics_process(d):
 if hidden:
  velocity=Vector3.ZERO
  return
 var x=Input.get_action_strength("move_right")-Input.get_action_strength("move_left")+float(mobile_move.right)-float(mobile_move.left)
 var z=Input.get_action_strength("move_back")-Input.get_action_strength("move_forward")+float(mobile_move.back)-float(mobile_move.forward)
 var v=(transform.basis*Vector3(x,0,z)).normalized()
 var moving=v.length()>0.05
 var fast=Input.is_action_pressed("sprint") or mobile_sprint
 var sp=5.0 if fast else 3.4
 velocity.x=v.x*sp
 velocity.z=v.z*sp
 if not is_on_floor():
  velocity.y-=18*d
 else:
  velocity.y=0
  apply_floor_snap()
 move_and_slide()
 if moving:
  bob_time+=d*(12.0 if fast else 8.0)
  $Head.position.y=0.55+sin(bob_time)*0.025
 else:
  $Head.position.y=move_toward($Head.position.y,0.55,d*0.12)
