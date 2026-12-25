extends Node3D
const PLAYER=preload("res://scripts/player.gd")
const NPC=preload("res://scripts/grandparent.gd")
const TOUCH=preload("res://scripts/touch_controls.gd")
var touch
var player
var npcs=[]
var anger=0.0
var chaos=0
var started=false
var menu:CanvasLayer
var hud:CanvasLayer
var props=[]
var msg=""
var msg_time=0.0
var water_level=0.0
var water_mesh:MeshInstance3D
var caught=false
var settings_config=ConfigFile.new()
var master_volume=0.8
var music_volume=0.72
var camera_sensitivity=1.0

func _ready():
 randomize()
 _load_user_settings()
 build_house()
 build_navigation()
 player=CharacterBody3D.new()
 player.set_script(PLAYER)
 player.look_sensitivity_scale=camera_sensitivity
 player.position=Vector3(0,1,4.5)
 add_child(player)
 player.set_physics_process(false)
 spawn_npcs()
 build_hud()
 show_menu()
 if get_tree().get_meta("autostart",false):
  get_tree().remove_meta("autostart")
  start_game()

func mat(col,rough=0.9,metal=0.0):
 var m=StandardMaterial3D.new()
 m.albedo_color=col
 m.roughness=rough
 m.metallic=metal
 return m

func surface_mat(surface_name:String,col:Color):
 var shader=Shader.new()
 shader.code="""
shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
uniform vec4 base_color : source_color;
uniform int surface_kind = 0;
varying vec3 world_pos;
varying vec3 world_normal;
float hash21(vec2 p) {
 p=fract(p*vec2(123.34,456.21));
 p+=dot(p,p+45.32);
 return fract(p.x*p.y);
}
float noise21(vec2 p) {
 vec2 i=floor(p);
 vec2 f=fract(p);
 f=f*f*(3.0-2.0*f);
 float a=hash21(i);
 float b=hash21(i+vec2(1.0,0.0));
 float c=hash21(i+vec2(0.0,1.0));
 float d=hash21(i+vec2(1.0,1.0));
 return mix(mix(a,b,f.x),mix(c,d,f.x),f.y);
}
void vertex() {
 world_pos=(MODEL_MATRIX*vec4(VERTEX,1.0)).xyz;
 world_normal=normalize((MODEL_MATRIX*vec4(NORMAL,0.0)).xyz);
}
void fragment() {
 vec3 p=world_pos;
 float broad_noise=noise21(p.xz*0.42);
 float fine_noise=noise21(p.xz*5.5);
 float grain=(broad_noise-0.5)*0.075+(fine_noise-0.5)*0.035;
 float shade=1.0;
 if(surface_kind==1) {
  vec2 plank=floor(vec2(p.x*1.6,p.z*1.25));
  float seam=min(fract(p.x*1.6),fract(p.z*1.25));
  float joint=1.0-smoothstep(0.012,0.035,seam);
  float stagger=1.0-smoothstep(0.965,0.985,fract(p.z*0.42+floor(p.x*1.6)*0.37));
  float long_grain=sin(p.x*31.0+sin(p.z*4.0)*2.0)*0.022;
  float knots=noise21(vec2(p.x*1.9,p.z*0.65));
  shade-=joint*0.24+stagger*0.09;
  shade+=long_grain+(knots-0.5)*0.07;
  grain+=hash21(plank)*0.035;
 } else if(surface_kind==2) {
  float stripe=1.0-smoothstep(0.965,0.985,fract(p.x*2.2));
  float motif=1.0-smoothstep(0.91,0.94,fract(p.y*1.35))*smoothstep(0.82,0.85,fract(p.x*0.72));
  vec2 wall_uv=abs(world_normal.z)>abs(world_normal.x) ? p.xy : p.zy;
  vec2 floral_cell=fract(wall_uv*vec2(0.72,1.05))-0.5;
  float floral_ring=1.0-smoothstep(0.025,0.065,abs(length(floral_cell*vec2(1.0,0.82))-0.235));
  float floral_center=1.0-smoothstep(0.045,0.075,length(floral_cell));
  float diamond=1.0-smoothstep(0.018,0.05,abs(abs(floral_cell.x)+abs(floral_cell.y)-0.47));
  float plaster=noise21(wall_uv*3.8)*0.045;
  shade-=stripe*0.045+motif*0.025+floral_ring*0.055+floral_center*0.075+diamond*0.035;
  grain+=hash21(floor(wall_uv*8.0))*0.018+plaster;
 } else {
  grain+=hash21(floor(p.xy*12.0))*0.025;
 }
 ALBEDO=base_color.rgb*(shade+grain);
 ROUGHNESS=0.91;
}
"""
 var sm=ShaderMaterial.new()
 sm.shader=shader
 sm.set_shader_parameter("base_color",col)
 var kind=0
 var lower=surface_name.to_lower()
 if lower.contains("floor") or lower.contains("ground") or lower.contains("stair"):
  kind=1
 elif lower.contains("wall") or lower.contains("partition") or lower.contains("ceiling"):
  kind=2
 sm.set_shader_parameter("surface_kind",kind)
 return sm

func box(n,p,s,col,solid=true):
 var b=StaticBody3D.new() if solid else Node3D.new()
 b.name=n
 b.position=p
 var mi=MeshInstance3D.new()
 var mesh=BoxMesh.new()
 mesh.size=s
 mi.mesh=mesh
 mi.material_override=surface_mat(n,col)
 b.add_child(mi)
 if solid:
  var c=CollisionShape3D.new()
  var sh=BoxShape3D.new()
  sh.size=s
  c.shape=sh
  b.add_child(c)
 add_child(b)
 return b

func decor(n,p,s,col):
 return box(n,p,s,col,false)

func build_house():
 var env=WorldEnvironment.new()
 var e=Environment.new()
 e.background_mode=Environment.BG_SKY
 e.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
 e.ambient_light_color=Color(0.17,0.18,0.20)
 e.ambient_light_energy=0.74
 e.tonemap_mode=Environment.TONE_MAPPER_FILMIC
 e.fog_enabled=true
 e.fog_light_color=Color(0.10,0.115,0.14)
 e.fog_density=0.008
 env.environment=e
 add_child(env)
 var sun=DirectionalLight3D.new()
 sun.rotation_degrees=Vector3(-48,-25,0)
 sun.light_energy=0.24
 sun.shadow_enabled=true
 sun.directional_shadow_max_distance=24.0
 add_child(sun)
 box("Ground",Vector3(0,-0.25,0),Vector3(22,.5,18),Color(.065,.07,.08))
 box("First floor",Vector3(0,0,0),Vector3(16,.15,12),Color(.20,.20,.19))
 # Split the upper floor around the stairwell so the second storey is reachable.
 box("Second floor north",Vector3(0,3.8,-1.95),Vector3(16,.18,8.1),Color(.17,.17,.17))
 box("Second floor south",Vector3(0,3.8,5.325),Vector3(16,.18,1.35),Color(.17,.17,.17))
 box("Second floor east",Vector3(3.8,3.8,3.375),Vector3(8.4,.18,2.55),Color(.17,.17,.17))
 box("Second floor west",Vector3(-6.9,3.8,3.375),Vector3(2.2,.18,2.55),Color(.17,.17,.17))
 box("Ceiling",Vector3(0,6.8,0),Vector3(16,.2,12),Color(.065,.07,.08))
 box("North wall",Vector3(0,3.3,-6),Vector3(16,6.6,.25),Color(.21,.21,.22))
 box("South wall",Vector3(0,3.3,6),Vector3(16,6.6,.25),Color(.20,.20,.21))
 box("West wall",Vector3(-8,3.3,0),Vector3(.25,6.6,12),Color(.19,.20,.21))
 box("East wall",Vector3(8,3.3,0),Vector3(.25,6.6,12),Color(.19,.20,.21))
 # Interior partitions create a hallway, kitchen and living room.
 # Interior walls are split into sections, leaving passable door openings.
 box("Partition A north",Vector3(-3,1.5,-3.9),Vector3(.18,3,3.7),Color(.23,.22,.22))
 box("Partition A south",Vector3(-3,1.5,1.325),Vector3(.18,3,1.95),Color(.23,.22,.22))
 box("Partition B north",Vector3(3,1.5,-1.7),Vector3(.18,3,2.6),Color(.23,.22,.22))
 box("Partition B south",Vector3(3,1.5,3.5),Vector3(.18,3,3.0),Color(.23,.22,.22))
 box("Upper partition A north",Vector3(-3,5.25,-3.9),Vector3(.18,2.7,3.7),Color(.18,.19,.20))
 box("Upper partition A south",Vector3(-3,5.25,1.225),Vector3(.18,2.7,1.75),Color(.18,.19,.20))
 box("Upper partition B north",Vector3(3,5.25,-1.7),Vector3(.18,2.7,2.6),Color(.18,.19,.20))
 box("Upper partition B south",Vector3(3,5.25,3.5),Vector3(.18,2.7,3.0),Color(.18,.19,.20))
 for i in range(10):
  decor("Stair "+str(i),Vector3(-5.4+i*.52,.2+i*.36,3.4),Vector3(.60,.25,2.1),Color(.34,.23,.15))
 _add_stair_ramp()
 for side in [-1,1]:
  # Sloped handrails follow the full stair run; short balusters sit below them.
  var rail=decor("Stair handrail",Vector3(-3.05,2.25,3.4+side*.92),Vector3(5.15,.13,.13),Color(.20,.13,.085))
  rail.rotation.z=deg_to_rad(28.0)
  for step in range(10):
   decor("Stair baluster",Vector3(-5.25+step*.48,.52+step*.34,3.4+side*.88),Vector3(.075,.72,.075),Color(.19,.12,.08))
  decor("Stair newel post",Vector3(-5.45,.48,3.4+side*.92),Vector3(.18,.95,.18),Color(.18,.11,.075))
  decor("Stair newel cap",Vector3(-5.45,1.0,3.4+side*.92),Vector3(.25,.12,.25),Color(.30,.20,.12))
 # Living room furniture
 box("Sofa base",Vector3(-5.5,.48,-3.7),Vector3(2.8,.65,1.05),Color(.20,.10,.09))
 box("Sofa back",Vector3(-5.5,1.0,-4.12),Vector3(2.8,.95,.25),Color(.25,.13,.12))
 for x in [-6.5,-5.5,-4.5]:
  box("Sofa cushion",Vector3(x,.84,-3.65),Vector3(.82,.18,.82),Color(.38,.22,.20),false)
 box("Coffee table",Vector3(-5.3,.55,-1.7),Vector3(2.0,.12,1.1),Color(.28,.18,.12))
 for x in [-6.1,-4.5]:
  for z in [-2.1,-1.3]:
   decor("Table leg",Vector3(x,.27,z),Vector3(.10,.52,.10),Color(.18,.12,.08))
 make_prop("Ваза",Vector3(-5.2,1.05,-1.7),Vector3(.42,.72,.42),"vase")
 make_prop("Шкаф",Vector3(5.5,1.1,2),Vector3(1.2,2,.7),"cabinet")
 make_prop("Укрытие",Vector3(-5.5,1.2,1.5),Vector3(1.1,2.4,.8),"hide")
 make_prop("Кран",Vector3(5.1,1,-1.2),Vector3(.5,.9,.5),"tap")
 make_prop("Телевизор",Vector3(-5.5,1.35,-5.35),Vector3(1.6,1.0,.18),"tv")
 make_prop("Ящик",Vector3(5.4,.75,-4.5),Vector3(.9,1.2,.65),"drawer")
 # Kitchen island and cabinets
 box("Refrigerator body",Vector3(6.75,1.35,-4.75),Vector3(1.25,2.55,1.0),Color(.42,.43,.42))
 decor("Refrigerator door",Vector3(6.75,1.38,-4.20),Vector3(1.13,2.38,.06),Color(.55,.55,.52))
 decor("Fridge handle",Vector3(6.30,1.45,-4.14),Vector3(.045,.78,.05),Color(.18,.19,.19))
 box("Stove top",Vector3(5.15,1.14,-1.0),Vector3(1.1,.07,.8),Color(.13,.14,.15))
 for x in [4.85,5.45]:
  for z in [-1.25,-.75]:
   var burner=MeshInstance3D.new()
   var burner_mesh=CylinderMesh.new()
   burner_mesh.top_radius=.16
   burner_mesh.bottom_radius=.16
   burner_mesh.height=.035
   burner.mesh=burner_mesh
   burner.position=Vector3(x,1.20,z)
   burner.material_override=mat(Color(.035,.035,.035),.45,.65)
   add_child(burner)
 for i in range(3):
  decor("Kitchen upper cabinet",Vector3(4.4+i*.9,2.25,-5.45),Vector3(.82,.95,.5),Color(.30,.20,.13))
  decor("Kitchen cabinet handle",Vector3(4.4+i*.9+.28,2.22,-5.17),Vector3(.035,.18,.035),Color(.48,.35,.18))
 # Architectural trim, ceiling joists and worn runner make the rooms read as a lived-in old house.
 for z in [-5.55,5.55]:
  decor("Timber baseboard",Vector3(0,.18,z),Vector3(15.5,.22,.12),Color(.16,.105,.07))
 for x in [-7.55,7.55]:
  decor("Timber baseboard",Vector3(x,.18,0),Vector3(.12,.22,11.5),Color(.16,.105,.07))
 for x in [-6.0,-2.0,2.0,6.0]:
  decor("Ceiling joist",Vector3(x,6.62,0),Vector3(.16,.28,11.5),Color(.17,.115,.08))
  decor("Upper ceiling joist",Vector3(x,3.66,0),Vector3(.12,.18,11.5),Color(.19,.13,.09))
 # Door frames are aligned with the actual openings in the cross-walls.
 # Each opening is framed at its two ends, with a timber lintel above.
 for spec in [[-3.0,-2.05,0.35],[3.0,-0.40,2.00]]:
  var wall_x:float=spec[0]
  var edge_a:float=spec[1]
  var edge_b:float=spec[2]
  var center_z:float=(edge_a+edge_b)*0.5
  for edge_z in [edge_a,edge_b]:
   decor("Door jamb",Vector3(wall_x,1.5,edge_z),Vector3(.24,3.0,.18),Color(.18,.115,.075))
  decor("Door lintel",Vector3(wall_x,2.94,center_z),Vector3(.24,.18,abs(edge_b-edge_a)+.18),Color(.18,.115,.075))
  decor("Door threshold",Vector3(wall_x,.12,center_z),Vector3(.28,.12,abs(edge_b-edge_a)),Color(.20,.13,.085))
  decor("Door hinge plate",Vector3(wall_x-.14,1.1,edge_a+.16),Vector3(.025,.20,.07),Color(.42,.30,.15))
 # Matching upper-floor frames.
 for spec in [[-3.0,-2.05,0.35],[3.0,-0.40,2.00]]:
  var wall_x:float=spec[0]
  var edge_a:float=spec[1]
  var edge_b:float=spec[2]
  var center_z:float=(edge_a+edge_b)*0.5
  for edge_z in [edge_a,edge_b]:
   decor("Upper door jamb",Vector3(wall_x,5.25,edge_z),Vector3(.22,2.7,.16),Color(.17,.11,.075))
  decor("Upper door lintel",Vector3(wall_x,6.52,center_z),Vector3(.22,.16,abs(edge_b-edge_a)+.16),Color(.17,.11,.075))
 # Half-open, worn interior doors and brass handles make the partitions feel inhabited.
 var lower_door=decor("Half open living room door",Vector3(-2.94,1.48,-.82),Vector3(.12,2.78,1.02),Color(.20,.13,.085))
 lower_door.rotation.y=deg_to_rad(-24.0)
 decor("Living door inset",Vector3(-2.84,1.48,-.82),Vector3(.035,2.42,.72),Color(.27,.18,.12))
 var lower_handle=decor("Living door handle",Vector3(-2.72,1.42,-.43),Vector3(.06,.12,.12),Color(.55,.38,.16))
 var upper_door=decor("Half open upstairs door",Vector3(3.0,5.18,2.48),Vector3(.12,2.48,1.0),Color(.19,.12,.08))
 upper_door.rotation.y=deg_to_rad(18.0)
 decor("Upper door inset",Vector3(3.07,5.18,2.48),Vector3(.035,2.12,.70),Color(.25,.16,.11))
 decor("Upper door handle",Vector3(3.17,5.12,2.88),Vector3(.06,.12,.12),Color(.55,.38,.16))
 # Weathered trim, picture ledges and old-house details around the staircase.
 for y in [1.32,2.62,4.35,5.75]:
  decor("Stairwell wall moulding",Vector3(-7.82,y,3.4),Vector3(.08,.06,3.2),Color(.17,.115,.08))
 for z in [2.0,4.8]:
  decor("Stair landing trim",Vector3(-5.8,3.9,z),Vector3(2.2,.12,.12),Color(.18,.12,.08))
 # Scuffed patches and dark timber edging around the stair opening.
 decor("Landing edge timber",Vector3(-3.1,3.91,2.05),Vector3(5.0,.12,.16),Color(.14,.09,.06))
 decor("Landing edge timber",Vector3(-3.1,3.91,4.68),Vector3(5.0,.12,.16),Color(.14,.09,.06))
 # A few small objects break up the empty counters and make the rooms readable.
 decor("Kitchen chopping board",Vector3(4.55,1.13,-.78),Vector3(.62,.055,.38),Color(.42,.28,.16))
 decor("Ceramic bowl",Vector3(5.85,1.18,-.82),Vector3(.34,.14,.34),Color(.48,.43,.36))
 decor("Dining plate",Vector3(.45,1.0,-3.75),Vector3(.38,.035,.38),Color(.63,.59,.51))
 decor("Dining cup",Vector3(1.48,1.10,-3.72),Vector3(.16,.20,.16),Color(.55,.49,.39))
 decor("Wall clock rim",Vector3(5.95,2.35,-5.78),Vector3(.72,.72,.10),Color(.22,.15,.10))
 decor("Wall clock face",Vector3(5.95,2.35,-5.71),Vector3(.58,.58,.045),Color(.63,.57,.45))
 decor("Clock hand vertical",Vector3(5.95,2.48,-5.67),Vector3(.025,.25,.02),Color(.12,.10,.08))
 decor("Clock hand horizontal",Vector3(6.08,2.35,-5.67),Vector3(.25,.025,.02),Color(.12,.10,.08))
 # Old framed family photographs along the corridor; dark glass catches the weak light.
 for frame_spec in [[Vector3(-7.80,2.45,-2.5),false],[Vector3(-7.80,2.45,0.2),false],[Vector3(2.0,2.45,-5.80),true],[Vector3(4.0,2.45,-5.80),true]]:
  var fp:Vector3=frame_spec[0]
  var on_north:bool=frame_spec[1]
  var frame_size:=Vector3(0.10,0.78,0.62) if not on_north else Vector3(0.62,0.78,0.10)
  var picture_size:=Vector3(0.035,0.62,0.46) if not on_north else Vector3(0.46,0.62,0.035)
  decor("Dark timber picture frame",fp,frame_size,Color(0.16,0.105,0.07))
  var picture=decor("Faded family photograph",fp+ (Vector3(0.065,0,0) if not on_north else Vector3(0,0,0.065)),picture_size,Color(0.30,0.30,0.27))
  picture.get_child(0).material_override=mat(Color(0.29,0.28,0.25),0.98)
 # Weak amber wall sconces provide pools of light instead of uniformly lit rooms.
 for light_spec in [[Vector3(-7.72,2.55,-4.7),false],[Vector3(-7.72,2.55,2.5),false],[Vector3(5.8,2.55,-5.78),true]]:
  var lp:Vector3=light_spec[0]
  var north_wall:bool=light_spec[1]
  var base_size:=Vector3(.12,.30,.22) if not north_wall else Vector3(.22,.30,.12)
  decor("Wall sconce backing",lp,base_size,Color(.18,.12,.08))
  var bulb:=MeshInstance3D.new()
  var bulb_mesh:=SphereMesh.new()
  bulb_mesh.radius=.075
  bulb_mesh.height=.15
  bulb.mesh=bulb_mesh
  bulb.position=lp+(Vector3(.10,0,0) if not north_wall else Vector3(0,0,.10))
  bulb.material_override=mat(Color(.95,.55,.25),.35)
  add_child(bulb)
  var glow:=OmniLight3D.new()
  glow.position=bulb.position
  glow.light_color=Color(1.0,.48,.22)
  glow.light_energy=.34
  glow.omni_range=3.6
  glow.shadow_enabled=false
  add_child(glow)
 # Worn ceiling fixture in the centre of the downstairs hall.
 decor("Ceiling lamp mount",Vector3(0,6.56,-.5),Vector3(.58,.12,.58),Color(.16,.12,.09))
 var ceiling_globe:=MeshInstance3D.new()
 var globe_mesh:=SphereMesh.new()
 globe_mesh.radius=.22
 globe_mesh.height=.32
 ceiling_globe.mesh=globe_mesh
 ceiling_globe.position=Vector3(0,6.34,-.5)
 ceiling_globe.material_override=mat(Color(.75,.56,.35),.45)
 add_child(ceiling_globe)
 var ceiling_light:=OmniLight3D.new()
 ceiling_light.position=Vector3(0,6.25,-.5)
 ceiling_light.light_color=Color(1.0,.66,.42)
 ceiling_light.light_energy=.52
 ceiling_light.omni_range=6.5
 ceiling_light.shadow_enabled=false
 add_child(ceiling_light)
 # Faded runner rug and small floorboards in the main hall.
 decor("Hall runner",Vector3(0,.085,2.0),Vector3(2.0,.025,5.4),Color(.22,.075,.065))
 for z in [-.5,.2,.9,1.6,2.3,3.0,3.7,4.4]:
  decor("Rug border",Vector3(0,.103,z),Vector3(2.0,.018,.035),Color(.48,.29,.16))
 box("Kitchen counter",Vector3(5.2,1.0,-1.0),Vector3(3.0,.18,1.1),Color(.48,.43,.36))
 box("Kitchen base",Vector3(5.2,.48,-1.0),Vector3(2.8,.85,.9),Color(.31,.22,.15))
 for x in [4.1,5.2,6.3]:
  decor("Cabinet door",Vector3(x,.48,-.535),Vector3(.95,.65,.035),Color(.48,.34,.23))
 decor("Sink",Vector3(5.1,1.12,-1.0),Vector3(.8,.06,.55),Color(.22,.24,.25),)
 # Dining table and chairs
 box("Dining table",Vector3(1.0,.9,-3.8),Vector3(2.5,.15,1.25),Color(.35,.23,.15))
 for x in [-.05,2.05]:
  for z in [-4.25,-3.35]:
   box("Chair seat",Vector3(x,.52,z),Vector3(.65,.12,.65),Color(.28,.18,.12))
   box("Chair back",Vector3(x,.95,z+.27),Vector3(.65,.85,.10),Color(.28,.18,.12))
 # Upstairs bedroom
 # Upstairs room dressing: timber trim, bedside lamp and a worn chest.
 decor("Upper baseboard north",Vector3(0,3.98,-5.78),Vector3(15.5,.18,.12),Color(.17,.11,.075))
 decor("Upper baseboard east",Vector3(7.78,3.98,0),Vector3(.12,.18,11.5),Color(.17,.11,.075))
 box("Bed frame",Vector3(-5.3,4.25,-3.6),Vector3(2.5,.35,2.8),Color(.28,.18,.13))
 box("Mattress",Vector3(-5.3,4.5,-3.6),Vector3(2.4,.28,2.7),Color(.62,.56,.47))
 for x in [-6.0,-4.7]:
  box("Pillow",Vector3(x,4.68,-4.45),Vector3(.85,.18,.55),Color(.78,.73,.65),false)
 make_prop("Верхний шкаф",Vector3(5.7,5,-3.8),Vector3(1,2.2,.8),"hide")
 box("Bedside table",Vector3(-3.3,4.5,-4.3),Vector3(.8,.9,.8),Color(.32,.21,.14))
 decor("Bedside lamp base",Vector3(-3.3,5.0,-4.3),Vector3(.22,.12,.22),Color(.24,.16,.10))
 decor("Bedside lamp shade",Vector3(-3.3,5.22,-4.3),Vector3(.42,.38,.42),Color(.54,.39,.22))
 var bedside_light=OmniLight3D.new()
 bedside_light.position=Vector3(-3.3,5.2,-4.3)
 bedside_light.light_color=Color(1.0,.62,.36)
 bedside_light.light_energy=.42
 bedside_light.omni_range=3.0
 add_child(bedside_light)
 # Four recessed windows: two on the north wall and two on the east wall.
 # Each has a real cross-frame, deep sill and heavy curtains.
 for spec in [[Vector3(-2.0,2.05,-5.82),false],[Vector3(-2.0,5.05,-5.82),false],[Vector3(7.82,2.05,0.0),true],[Vector3(7.82,5.05,0.0),true]]:
  var wp:Vector3=spec[0]
  var side_window:bool=spec[1]
  var glass_size:=Vector3(.06,1.42,1.82) if side_window else Vector3(1.82,1.42,.06)
  var frame_long:=Vector3(.12,1.58,1.98) if side_window else Vector3(1.98,1.58,.12)
  var gm=mat(Color(.10,.16,.19),.24,.08)
  gm.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
  var glass=decor("Old window glass",wp,glass_size,Color(.10,.17,.22))
  glass.get_child(0).material_override=gm
  if side_window:
   for off in [-.94,.94]:
    decor("Window vertical frame",wp+Vector3(0,0,off),Vector3(.12,1.58,.10),Color(.17,.11,.075))
   decor("Window centre mullion",wp,Vector3(.14,1.48,.075),Color(.17,.11,.075))
   decor("Window crossbar",wp,Vector3(.14,.08,1.88),Color(.17,.11,.075))
   decor("Window sill",wp+Vector3(-.06,-.78,0),Vector3(.24,.12,2.08),Color(.20,.13,.09))
   for side in [-1,1]:
    decor("Heavy curtain",wp+Vector3(-.10,0,side*1.12),Vector3(.20,1.65,.38),Color(.20,.12,.12))
  else:
   for off in [-.94,.94]:
    decor("Window vertical frame",wp+Vector3(off,0,0),Vector3(.10,1.58,.12),Color(.17,.11,.075))
   decor("Window centre mullion",wp,Vector3(.075,1.48,.14),Color(.17,.11,.075))
   decor("Window crossbar",wp,Vector3(1.88,.08,.14),Color(.17,.11,.075))
   decor("Window sill",wp+Vector3(0,-.78,.06),Vector3(2.08,.12,.24),Color(.20,.13,.09))
   for side in [-1,1]:
    decor("Heavy curtain",wp+Vector3(side*1.12,0,.10),Vector3(.38,1.65,.20),Color(.20,.12,.12))
  var curtain_rod=decor("Curtain rod",wp+Vector3(0,.88,.12),Vector3(2.35,.055,.055) if not side_window else Vector3(.055,.055,2.35),Color(.30,.20,.12))
  
 # Wainscoting and narrow wall rails add depth to the long hall and living room.
 for z in [-5.72,5.72]:
  decor("Lower wall panel rail",Vector3(0,1.02,z),Vector3(15.5,.10,.10),Color(.22,.145,.09))
  for x in [-6.8,-4.5,-2.2,0,2.2,4.5,6.8]:
   decor("Wall panel stile",Vector3(x,.62,z),Vector3(.07,.75,.07),Color(.20,.13,.085))
   decor("Wall panel inset",Vector3(x+1.05,.62,z+.018),Vector3(1.9,.68,.025),Color(.28,.21,.16))
 for x in [-7.72,7.72]:
  decor("Side wall rail",Vector3(x,1.02,0),Vector3(.10,.10,11.5),Color(.22,.145,.09))
  for z in [-4.8,-2.4,0,2.4,4.8]:
   decor("Side wall panel stile",Vector3(x,.62,z),Vector3(.07,.75,.07),Color(.20,.13,.085))
 # Wall pictures, books, plant pots.
 for y in [1.9,5.2]:
  decor("Picture frame",Vector3(0,y,-5.82),Vector3(1.1,.85,.08),Color(.17,.11,.08))
  decor("Picture art",Vector3(0,y,-5.76),Vector3(.92,.67,.035),Color(.31,.34,.29))
 for i in range(5):
  decor("Books",Vector3(4.5+i*.16,1.55,2.42),Vector3(.13,.5,.45),[Color(.40,.16,.12),Color(.18,.28,.25),Color(.48,.37,.19)][i%3])
 for p in [Vector3(-6.8,.65,-2.5),Vector3(6.6,.65,4.7),Vector3(1.0,4.8,-2.2)]:
  decor("Plant pot",p,Vector3(.42,.5,.42),Color(.30,.16,.11))
  decor("Plant leaves",p+Vector3(0,.55,0),Vector3(.75,.85,.75),Color(.14,.25,.15))
 # Ceiling lamps and warm pools of light.
 for p in [Vector3(-5,2.8,-4),Vector3(5,2.8,-4),Vector3(-5,2.8,4),Vector3(5,2.8,4),Vector3(-5,6,-4),Vector3(5,6,-4)]:
  decor("Lamp shade",p,Vector3(.55,.14,.55),Color(.58,.42,.25))
  var l=OmniLight3D.new()
  l.position=p
  l.light_color=Color(1,.70,.46)
  l.light_energy=.68
  l.shadow_enabled=false
  l.omni_range=6.5
  add_child(l)
 water_mesh=MeshInstance3D.new()
 var water=PlaneMesh.new()
 water.size=Vector2(2.4,1.8)
 water_mesh.mesh=water
 water_mesh.position=Vector3(5.1,.16,-1.2)
 water_mesh.material_override=mat(Color(.12,.28,.34,.55),.18,.2)
 water_mesh.visible=false
 add_child(water_mesh)

 # The room plan is split into four readable rooms around the central hall.
 _build_reference_floorplan()

func _hide_reference_old_furniture() -> void:
 var old_names = [
  "Sofa base","Sofa back","Sofa cushion","Coffee table","Table leg",
  "Kitchen counter","Kitchen base","Cabinet door","Sink","Dining table",
  "Chair seat","Chair back","Refrigerator body","Refrigerator door","Fridge handle",
  "Stove top","Kitchen upper cabinet","Kitchen cabinet handle","Kitchen chopping board",
  "Ceramic bowl","Dining plate","Dining cup","Bed frame","Mattress","Pillow",
  "Bedside table","Bedside lamp base","Bedside lamp shade"
 ]
 for node in get_children():
  if node.name in old_names:
   node.visible = false
   for child in node.get_children():
    if child is CollisionShape3D:
     child.set_deferred("disabled", true)

func _build_reference_floorplan() -> void:
 _hide_reference_old_furniture()
 var wood := Color(0.30,0.19,0.12)
 var dark_wood := Color(0.17,0.105,0.065)
 var pale := Color(0.62,0.58,0.49)
 var tile := Color(0.43,0.42,0.37)
 var red := Color(0.28,0.075,0.065)
 var blue := Color(0.10,0.17,0.27)
 var green := Color(0.12,0.22,0.14)

 # Cross-partitions establish the four rooms on each floor, with door openings.
 for floor_y in [1.5,5.25]:
  for side in [-1.0,1.0]:
   var center_x: float = side * 5.45
   for segment in [-1.65,1.65]:
    box("Room divider",Vector3(center_x+segment,floor_y,0),Vector3(1.45,2.85,.18),Color(.20,.15,.11))
   for edge_x in [center_x-0.65,center_x+0.65]:
    decor("Room doorway post",Vector3(edge_x,floor_y,0),Vector3(.16,2.85,.22),dark_wood)
   decor("Room doorway lintel",Vector3(center_x, floor_y+1.35,0),Vector3(1.45,.16,.22),dark_wood)

 # FIRST FLOOR — pantry (north-west).
 decor("Pantry rug",Vector3(-5.4,.09,-3.8),Vector3(3.7,.025,3.5),Color(.19,.13,.09))
 for z in [-5.0,-3.8,-2.6]:
  box("Pantry shelving",Vector3(-7.15,1.35,z),Vector3(.42,2.45,.92),dark_wood)
  for y in [.55,1.15,1.75,2.25]:
   decor("Pantry shelf",Vector3(-6.88,y,z),Vector3(.78,.08,.92),wood)
   for i in range(3):
    decor("Pantry jar",Vector3(-6.92+i*.22,y+.16,z),Vector3(.13,.28,.16),[Color(.34,.23,.12),Color(.23,.29,.19),Color(.42,.18,.12)][i%3])
 box("Pantry chest",Vector3(-4.3,.55,-4.5),Vector3(1.1,1.0,.75),wood)

 # FIRST FLOOR — bathroom (north-east), tiled with tub, sink and toilet.
 box("Bathroom tiled floor",Vector3(5.35,.09,-3.7),Vector3(4.7,.035,4.2),tile,false)
 box("Bathroom bathtub",Vector3(6.45,.48,-4.35),Vector3(1.55,.72,2.05),pale)
 decor("Bathtub inner basin",Vector3(6.45,.86,-4.35),Vector3(1.28,.08,1.78),Color(.72,.70,.62))
 box("Bathroom sink pedestal",Vector3(4.0,.62,-2.75),Vector3(.42,1.1,.42),pale)
 decor("Bathroom sink basin",Vector3(4.0,1.2,-2.75),Vector3(.95,.16,.62),Color(.70,.68,.59))
 decor("Bathroom mirror",Vector3(4.0,2.15,-5.72),Vector3(1.0,1.1,.08),Color(.35,.40,.41))
 box("Bathroom toilet base",Vector3(5.1,.35,-2.5),Vector3(.62,.55,.82),pale)
 decor("Bathroom toilet seat",Vector3(5.1,.66,-2.5),Vector3(.68,.12,.88),Color(.72,.70,.62))
 decor("Bathroom shower curtain",Vector3(6.2,1.55,-3.1),Vector3(.08,2.25,1.65),blue)

 # FIRST FLOOR — kitchen (south-west): cabinets, stove, fridge and dining table.
 decor("Kitchen rug tile",Vector3(-5.4,.09,3.7),Vector3(4.5,.025,4.1),tile)
 box("Kitchen worktop",Vector3(-6.7,1.0,4.45),Vector3(1.2,.18,2.6),wood)
 box("Kitchen lower cabinets",Vector3(-6.7,.52,4.45),Vector3(1.12,.82,2.5),dark_wood)
 for z in [3.45,4.45,5.45]:
  decor("Kitchen cabinet front",Vector3(-6.08,.55,z),Vector3(.05,.62,.86),wood)
 box("Kitchen refrigerator",Vector3(-7.0,1.3,1.55),Vector3(.9,2.4,.95),Color(.48,.47,.42))
 box("Kitchen stove",Vector3(-5.75,1.12,4.4),Vector3(.85,.12,.85),Color(.12,.12,.12))
 for x in [-6.0,-5.5]:
  for z in [4.15,4.65]:
   var burner := MeshInstance3D.new()
   var burner_mesh := CylinderMesh.new()
   burner_mesh.top_radius=.13
   burner_mesh.bottom_radius=.13
   burner_mesh.height=.035
   burner.mesh=burner_mesh
   burner.position=Vector3(x,1.2,z)
   burner.material_override=mat(Color(.035,.035,.035),.4,.5)
   add_child(burner)
 box("Kitchen dining table",Vector3(-4.7,.9,2.6),Vector3(2.15,.14,1.25),wood)
 for x in [-5.55,-3.85]:
  for z in [2.05,3.15]:
   box("Kitchen chair seat",Vector3(x,.52,z),Vector3(.58,.12,.58),dark_wood)
   decor("Kitchen chair back",Vector3(x,.95,z+.25),Vector3(.58,.82,.10),wood)
 for x in [-5.4,-4.2]:
  decor("Kitchen plate",Vector3(x,1.0,2.55),Vector3(.34,.035,.34),pale)

 # FIRST FLOOR — living room (south-east).
 decor("Living room rug",Vector3(5.25,.10,3.7),Vector3(3.8,.035,3.5),red)
 box("Living sofa base",Vector3(6.65,.48,4.0),Vector3(1.0,.62,2.6),green)
 box("Living sofa back",Vector3(7.05,1.0,4.0),Vector3(.22,.95,2.6),green)
 for z in [3.15,4.0,4.85]:
  decor("Living sofa cushion",Vector3(6.55,.83,z),Vector3(.82,.18,.78),Color(.18,.29,.19))
 box("Living coffee table",Vector3(4.55,.55,3.4),Vector3(1.45,.12,.85),wood)
 for x in [4.0,5.1]:
  for z in [3.05,3.75]:
   decor("Living table leg",Vector3(x,.28,z),Vector3(.09,.52,.09),dark_wood)
 decor("Living room cabinet",Vector3(4.15,1.05,5.45),Vector3(1.25,1.9,.55),dark_wood)

 # SECOND FLOOR — grandpa's workshop (north-west).
 decor("Workshop floor mat",Vector3(-5.4,3.91,-3.8),Vector3(4.4,.025,3.8),Color(.20,.14,.09))
 box("Workshop workbench",Vector3(-5.55,4.75,-4.5),Vector3(3.1,.16,.95),wood)
 for x in [-6.85,-5.55,-4.25]:
  decor("Workshop bench leg",Vector3(x,4.25,-4.5),Vector3(.12,.9,.12),dark_wood)
 for i in range(5):
  decor("Workshop tool",Vector3(-6.7+i*.52,4.9,-4.48),Vector3(.12,.28,.12),Color(.42,.38,.30))
 box("Workshop tool cabinet",Vector3(-7.1,4.85,-2.25),Vector3(.85,1.7,.75),dark_wood)
 for y in [4.35,4.85,5.35]:
  decor("Workshop drawer",Vector3(-6.62,y,-2.25),Vector3(.06,.32,.58),wood)

 # SECOND FLOOR — closet (north-east).
 for x in [4.1,5.5,6.9]:
  box("Upstairs closet shelf",Vector3(x,5.45,-4.9),Vector3(1.15,.12,1.15),wood)
  for y in [4.65,5.35,6.05]:
   decor("Closet storage box",Vector3(x,y,-4.9),Vector3(.72,.52,.72),[Color(.26,.17,.11),Color(.32,.23,.15),Color(.20,.16,.12)][int(x)%3])
 box("Closet wardrobe",Vector3(7.0,5.0,-2.25),Vector3(.9,2.0,.85),dark_wood)

 # SECOND FLOOR — grandparents' bedroom (south-west).
 decor("Grandparents bedroom rug",Vector3(-5.4,3.91,3.7),Vector3(3.8,.035,3.6),green)
 box("Grandparents bed frame",Vector3(-5.45,4.25,4.0),Vector3(2.5,.35,2.5),dark_wood)
 box("Grandparents mattress",Vector3(-5.45,4.5,4.0),Vector3(2.38,.25,2.38),red)
 for x in [-6.1,-4.8]:
  box("Grandparents pillow",Vector3(x,4.68,4.85),Vector3(.82,.16,.48),pale)
 box("Grandparents bedside table",Vector3(-3.65,4.45,4.75),Vector3(.72,.82,.68),wood)

 # SECOND FLOOR — Anton's bedroom (south-east).
 decor("Anton bedroom rug",Vector3(5.3,3.91,3.7),Vector3(3.8,.035,3.5),blue)
 box("Anton bed frame",Vector3(5.75,4.22,4.0),Vector3(2.35,.32,2.55),dark_wood)
 box("Anton mattress",Vector3(5.75,4.48,4.0),Vector3(2.25,.22,2.42),blue)
 for x in [5.15,6.35]:
  box("Anton pillow",Vector3(x,4.64,4.88),Vector3(.78,.15,.48),pale)
 box("Anton desk",Vector3(4.0,4.75,2.0),Vector3(1.65,.14,.78),wood)
 for x in [3.35,4.65]:
  decor("Anton desk leg",Vector3(x,4.25,2.0),Vector3(.10,.9,.10),dark_wood)
 decor("Anton red toy",Vector3(6.9,4.95,2.0),Vector3(.42,.42,.42),Color(.48,.055,.04))

 # Room labels are subtle diegetic plaques, not floating UI.
 for label_spec in [
  ["КЛАДОВКА",Vector3(-5.4,2.55,-5.68),false],
  ["ВАННАЯ",Vector3(5.3,2.55,-5.68),false],
  ["КУХНЯ",Vector3(-5.4,2.55,5.68),false],
  ["ГОСТИНАЯ",Vector3(5.3,2.55,5.68),false],
  ["МАСТЕРСКАЯ ДЕДА",Vector3(-5.4,6.25,-5.68),false],
  ["ЧУЛАН",Vector3(5.3,6.25,-5.68),false],
  ["СПАЛЬНЯ БАБКИ И ДЕДА",Vector3(-5.4,6.25,5.68),false],
  ["КОМНАТА АНТОНА",Vector3(5.3,6.25,5.68),false]
 ]:
  var plaque: Node3D = decor("Room name plaque",label_spec[1],Vector3(1.6,.28,.035),Color(.12,.085,.055))
  var label := Label3D.new()
  label.text=label_spec[0]
  label.font_size=28
  label.pixel_size=.006
  label.modulate=Color(.88,.78,.56)
  label.position=Vector3(0,0,.03)
  plaque.add_child(label)

func make_prop(n,p,s,k):
 var o=box(n,p,s,Color(.36,.24,.14))
 o.set_meta("kind",k)
 props.append(o)
 return o

func spawn_npcs():
 for spec in [["Бабушка",Vector3(-6.8,.95,-2.6)],["Дедушка",Vector3(4.2,.95,-3.0)]]:
  var n=CharacterBody3D.new()
  n.name=spec[0]
  n.set_script(NPC)
  n.position=spec[1]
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
 hud.add_child(touch)

func show_menu():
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
 player.set_physics_process(true)
 for n in npcs:
  n.set_physics_process(true)
 if not OS.has_feature("mobile"):
  Input.mouse_mode=Input.MOUSE_MODE_CAPTURED
 say("Антон, только ничего не натвори...",3)

func say(t,tm=2.5):
 msg=t
 msg_time=tm

func interact_action():
 if not started or caught: return
 var cam=player.get_node("Head/Camera3D")
 var q=PhysicsRayQueryParameters3D.create(cam.global_position,cam.global_position-cam.global_transform.basis.z*3.2)
 q.exclude=[player.get_rid()]
 var hit=get_world_3d().direct_space_state.intersect_ray(q)
 if hit.is_empty(): return
 var o=hit.collider
 if not o.has_meta("kind"): return
 var k=o.get_meta("kind")
 if k=="hide":
  if not player.hidden:
   player.hide_in_closet()
   say("Антон затаился. Не шуми...")
  else:
   player.hide_in_closet()
   say("Ты выбрался из укрытия.")
  return
 if o.has_meta("used") and o.get_meta("used"):
  say("Здесь больше нечего делать.")
  return
 o.set_meta("used",true)
 chaos+=1
 anger=min(100,anger+18)
 match k:
  "vase":
   o.visible=false
   o.get_child(1).set_deferred("disabled",true)
   say("Ваза разбита. Бабушка: «АНТО-О-ОН!»")
  "cabinet":
   o.scale.y=.55
   say("Шкаф зашатался. Кажется, они услышали.")
  "tap":
   water_level=1.0
   water_mesh.visible=true
   say("Кран открыт. На кухне начинает разливаться вода...")
  "tv":
   say("Телевизор включился с громким треском.")
  "drawer":
   o.position.y-=.25
   say("Ящик выдвинут. Внутри старые фотографии.")
 if has_node("/root/AudioManager"):
  AudioManager.play_sfx("knock" if k=="vase" else "creak")
 for n in npcs:
  n.anger=anger

func toggle_hide():
 if not started or caught:
  return
 if player.hidden:
  player.hide_in_closet()
  say("Ты выбрался из укрытия.")
  return
 for prop in props:
  if prop.get_meta("kind")=="hide" and player.global_position.distance_to(prop.global_position)<2.2:
   player.hide_in_closet()
   say("Антон затаился. Не шуми...")
   return
 say("Чтобы спрятаться, подойди к шкафу или другому укрытию.")

func _unhandled_input(event):
 if not started or caught:
  return
 if event is InputEventKey and event.pressed and not event.echo:
  if event.keycode==KEY_E:
   interact_action()
  elif event.keycode==KEY_H:
   toggle_hide()

func _process(d):
 if not started: return
 msg_time-=d
 hud.get_node("Message").text=msg if msg_time>0 else ""
 hud.get_node("Status").text="Раздражение: %d%%  |  Беспорядок: %d" %[int(anger),chaos]
 if water_level>0:
  water_mesh.scale.x=min(2.8,water_mesh.scale.x+d*.08)
  water_mesh.scale.z=min(2.2,water_mesh.scale.z+d*.06)
 for n in npcs:
  n.anger=anger
  n.target=player if anger>=25 else null
  if n.global_position.distance_to(player.global_position)<1.15 and not player.hidden and not caught and _can_see_player(n):
   caught=true
   Input.mouse_mode=Input.MOUSE_MODE_VISIBLE
   player.set_physics_process(false)
   if has_node("/root/AudioManager"):
    AudioManager.play_sfx("creak")
   _show_caught_overlay()
   break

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

func _add_stair_ramp():
 # Steps are visual only: a CharacterBody3D cannot walk up 36 cm risers.
 var low=Vector3(-5.9,.075,3.4)
 var high=Vector3(-0.4,3.89,3.4)
 var angle=atan2(high.y-low.y,high.x-low.x)
 var body=StaticBody3D.new()
 body.name="StairRamp"
 body.position=(low+high)*.5-Vector3(-sin(angle),cos(angle),0)*.1
 body.rotation.z=angle
 var shape=BoxShape3D.new()
 shape.size=Vector3(low.distance_to(high),.2,2.1)
 var col=CollisionShape3D.new()
 col.shape=shape
 body.add_child(col)
 add_child(body)

func build_navigation():
 var nm=NavigationMesh.new()
 nm.geometry_parsed_geometry_type=NavigationMesh.PARSED_GEOMETRY_STATIC_COLLIDERS
 nm.cell_size=.1
 nm.cell_height=.05
 nm.agent_radius=.4
 nm.agent_height=1.75
 nm.agent_max_climb=.15
 nm.agent_max_slope=45.0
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
