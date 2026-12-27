extends Control
# Multi-touch HUD. Godot's Button follows only the emulated mouse (one finger),
# so every finger is tracked here by its own index.

signal action_pressed
signal hide_pressed
signal slingshot_pressed

const MOVES := ["forward", "back", "left", "right"]
const LOOK_FROM := 0.38 # share of screen width where camera dragging starts
# Positions on the 1280x720 base screen; see rect_of() for wider or taller ones.
const LAYOUT := {
 "forward": ["▲", Rect2(105, 430, 84, 84)],
 "left": ["◀", Rect2(20, 515, 84, 84)],
 "right": ["▶", Rect2(190, 515, 84, 84)],
 "back": ["▼", Rect2(105, 600, 84, 84)],
 "sprint": ["БЕГ", Rect2(870, 570, 140, 80)],
 "hide": ["ПРЯТАТЬСЯ", Rect2(1030, 475, 220, 80)],
 "slingshot": ["РОГАТКА", Rect2(870, 475, 140, 80)],
 "action": ["ДЕЙСТВИЕ", Rect2(1030, 570, 220, 80)],
}

var player
var fingers := {} # touch index -> button name, "look" or ""
var panels := {}

func _ready() -> void:
 set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
 mouse_filter = Control.MOUSE_FILTER_IGNORE
 for key in LAYOUT:
  var panel := Button.new() # used only for its look
  panel.text = LAYOUT[key][0]
  panel.size = LAYOUT[key][1].size
  panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
  panel.focus_mode = Control.FOCUS_NONE
  panel.modulate.a = 0.75
  add_child(panel)
  panels[key] = panel
 resized.connect(_layout)
 _layout()

# The screen grows with stretch aspect=expand: keep arrows bottom-left
# and action buttons bottom-right.
func rect_of(key: String) -> Rect2:
 var rect: Rect2 = LAYOUT[key][1]
 rect.position.y += size.y - 720.0
 if rect.position.x > 640.0:
  rect.position.x += size.x - 1280.0
 return rect

func _layout() -> void:
 for key in panels:
  panels[key].position = rect_of(key).position

func _button_at(point: Vector2) -> String:
 for key in LAYOUT:
  if rect_of(key).has_point(point):
   return key
 return ""

func _input(event: InputEvent) -> void:
 if not is_visible_in_tree():
  return
 if event is InputEventScreenTouch:
  if event.pressed:
   _press(event.index, event.position)
  else:
   fingers.erase(event.index)
   _apply()
 elif event is InputEventScreenDrag and fingers.has(event.index):
  var role: String = fingers[event.index]
  if role == "look":
   player.look(event.relative)
  elif role == "" or role in MOVES:
   # Let the thumb slide from one arrow to another.
   var under := _button_at(event.position)
   fingers[event.index] = under if under in MOVES else ""
   _apply()

func _press(index: int, point: Vector2) -> void:
 var key := _button_at(point)
 if key == "":
  if point.x > size.x * LOOK_FROM and not fingers.values().has("look"):
   fingers[index] = "look"
  return
 fingers[index] = key
 _apply()
 if key == "action":
  action_pressed.emit()
 elif key == "hide":
  hide_pressed.emit()
 elif key == "slingshot":
  slingshot_pressed.emit()

func _apply() -> void:
 var held := fingers.values()
 for move in MOVES:
  player.mobile_move[move] = held.has(move)
 player.mobile_sprint = held.has("sprint")
 for key in panels:
  panels[key].modulate.a = 1.0 if held.has(key) else 0.75

func release_all() -> void:
 fingers.clear()
 _apply()

func _notification(what: int) -> void:
 if what == NOTIFICATION_APPLICATION_FOCUS_OUT or what == NOTIFICATION_APPLICATION_PAUSED:
  if player:
   release_all()
