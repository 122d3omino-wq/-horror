extends Node

const MUSIC_PATH := "res://audio/horror_music.wav"
const MENU_MUSIC_PATH := "res://audio/menu_music.wav"
const CHASE_MUSIC_PATH := "res://audio/chase_music.wav"
const AMBIENCE_PATH := "res://audio/house_ambience.wav"
const KNOCK_PATH := "res://audio/wood_knock.wav"
const CREAK_PATH := "res://audio/door_creak.wav"
const BREAK_GLASS_PATH := "res://audio/break_glass.wav"
const BREAK_PROP_PATH := "res://audio/break_prop.wav"

var music_player: AudioStreamPlayer
var menu_music_player: AudioStreamPlayer
var ambience_player: AudioStreamPlayer
var chase_music_player: AudioStreamPlayer
var sfx_player: AudioStreamPlayer
var music_volume := 0.72
var master_volume := 0.82
var streams: Dictionary = {}
var menu_active := true
var music_mode := "menu"
var music_transition: Tween

func _ready() -> void:
 _ensure_bus("Music", -4.0)
 _ensure_bus("Ambience", -8.0)
 _ensure_bus("SFX", -2.0)
 _load_streams()
 _start_player("MenuMusicPlayer", MENU_MUSIC_PATH, "Music", -1.5)
 _start_player("MusicPlayer", MUSIC_PATH, "Music", -60.0)
 _start_player("ChaseMusicPlayer", CHASE_MUSIC_PATH, "Music", -60.0)
 _start_player("AmbiencePlayer", AMBIENCE_PATH, "Ambience", -5.0)
 sfx_player = AudioStreamPlayer.new()
 sfx_player.name = "SFXPlayer"
 sfx_player.bus = "SFX"
 add_child(sfx_player)
 set_master_volume(master_volume)
 set_music_volume(music_volume)

func _ensure_bus(bus_name: String, volume_db: float) -> void:
 var idx := AudioServer.get_bus_index(bus_name)
 if idx < 0:
  AudioServer.add_bus()
  idx = AudioServer.bus_count - 1
  AudioServer.set_bus_name(idx, bus_name)
 AudioServer.set_bus_volume_db(idx, volume_db)

func _load_streams() -> void:
 for path in [MUSIC_PATH, MENU_MUSIC_PATH, CHASE_MUSIC_PATH, AMBIENCE_PATH, KNOCK_PATH, CREAK_PATH, BREAK_GLASS_PATH, BREAK_PROP_PATH]:
  if ResourceLoader.exists(path):
   var stream := load(path) as AudioStreamWAV
   if stream:
    if path == MUSIC_PATH or path == MENU_MUSIC_PATH or path == CHASE_MUSIC_PATH or path == AMBIENCE_PATH:
     stream.loop_mode = AudioStreamWAV.LOOP_FORWARD
     stream.loop_begin = 0
     stream.loop_end = int(stream.get_length() * stream.mix_rate)
    streams[path] = stream
  else:
   push_warning("Missing generated audio asset: " + path)

func _start_player(node_name: String, path: String, bus_name: String, level_db: float) -> void:
 if not streams.has(path):
  push_warning("Audio stream unavailable: " + path)
  return
 var p := AudioStreamPlayer.new()
 p.name = node_name
 p.stream = streams[path]
 p.bus = bus_name
 p.volume_db = level_db
 add_child(p)
 p.play()
 if path == MUSIC_PATH:
  music_player = p
 elif path == MENU_MUSIC_PATH:
  menu_music_player = p
 elif path == CHASE_MUSIC_PATH:
  chase_music_player = p
 elif path == AMBIENCE_PATH:
  ambience_player = p

func set_master_volume(value: float) -> void:
 master_volume = clampf(value, 0.0, 1.0)
 var idx := AudioServer.get_bus_index("Master")
 if idx >= 0:
  AudioServer.set_bus_volume_db(idx, linear_to_db(maxf(master_volume, 0.001)))

func set_music_volume(value: float) -> void:
 music_volume = clampf(value, 0.0, 1.0)
 var idx := AudioServer.get_bus_index("Music")
 if idx >= 0:
  AudioServer.set_bus_volume_db(idx, linear_to_db(maxf(music_volume, 0.001)))

func set_menu_active(active: bool) -> void:
 menu_active=active
 set_music_mode("menu" if active else "gameplay")

func set_chase_active(active: bool) -> void:
 if active:
  set_music_mode("chase")
 else:
  set_music_mode("menu" if menu_active else "gameplay")

func set_music_mode(mode: String) -> void:
 if mode==music_mode:
  return
 if not is_instance_valid(menu_music_player) or not is_instance_valid(music_player) or not is_instance_valid(chase_music_player):
  push_warning("Cannot switch music: one or more music tracks are unavailable.")
  return
 music_mode=mode
 if music_transition and music_transition.is_running():
  music_transition.kill()
 music_transition = create_tween().set_parallel(true)
 music_transition.tween_property(menu_music_player,"volume_db",-1.5 if mode=="menu" else -60.0,1.5)
 music_transition.tween_property(music_player,"volume_db",-1.5 if mode=="gameplay" else -60.0,1.5)
 music_transition.tween_property(chase_music_player,"volume_db",-1.5 if mode=="chase" else -60.0,1.5)

func play_sfx(kind: String) -> void:
 var path := CREAK_PATH
 if kind == "knock":
  path = KNOCK_PATH
 elif kind == "break_glass":
  path = BREAK_GLASS_PATH
 elif kind == "break_prop":
  path = BREAK_PROP_PATH
 if streams.has(path) and is_instance_valid(sfx_player):
  sfx_player.stream = streams[path]
  sfx_player.play()
