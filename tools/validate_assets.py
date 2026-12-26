#!/usr/bin/env python3
"""Validate the exact generated GLB assets before Godot imports the project."""
import hashlib, json, struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "Anton-Horror"
ASSETS = {
 "Granny": PROJECT / "models/characters/granny/Granny.glb",
 "Grandpa": PROJECT / "models/characters/grandpa/Grandpa.glb",
 "House": PROJECT / "models/environment/House.glb",
}
EXPECTED_ANIMATIONS = {"Idle-loop", "Walk-loop", "Run-loop", "Catch"}
EXPECTED_MD5 = {
 "Granny": "45bd17460a4bb575f169ecee3dc925af",
 "Grandpa": "f12aaa9477eb039a5d4bab9cfb3fb854",
 "House": "9486e4f9584d74bc63fcc1f8c9d9b72f",
}

def read_glb(path):
 data = path.read_bytes()
 assert len(data) >= 20, f"{path}: file is too short"
 magic, version, total = struct.unpack_from("<4sII", data, 0)
 assert magic == b"glTF" and version == 2 and total == len(data), f"{path}: invalid GLB header"
 json_size, chunk_type = struct.unpack_from("<I4s", data, 12)
 assert chunk_type == b"JSON", f"{path}: first chunk is not JSON"
 return data, json.loads(data[20:20 + json_size])

for name, path in ASSETS.items():
 assert path.is_file() and path.stat().st_size > 100_000, f"Missing or incomplete {name}: {path}"
 data, document = read_glb(path)
 md5 = hashlib.md5(data).hexdigest()
 assert md5 == EXPECTED_MD5[name], f"{name} source changed: expected {EXPECTED_MD5[name]}, got {md5}"
 if name in ("Granny", "Grandpa"):
  animations = {item.get("name") for item in document.get("animations", [])}
  assert EXPECTED_ANIMATIONS <= animations, f"{name} missing animations: {EXPECTED_ANIMATIONS - animations}"
  assert document.get("skins"), f"{name} has no rigged skin"
 else:
  nodes = [item.get("name", "") for item in document.get("nodes", [])]
  assert {"Spawn_player", "Spawn_granny", "Spawn_grandpa"} <= set(nodes)
  assert sum(item.startswith("Break_") for item in nodes) == 39
  assert sum(item.startswith("Hide_") for item in nodes) == 11
  assert sum(item.startswith("Light_") for item in nodes) == 11
  assert {"House-col", "StairRamp-colonly", "Railing-col", "FrontDoor-col", "Ground-col"} <= set(nodes)
 print(f"OK {name}: {path.stat().st_size:,} bytes, md5={md5}")

AUDIO_FILES = [
 PROJECT / "audio/horror_music.wav",
 PROJECT / "audio/house_ambience.wav",
 PROJECT / "audio/wood_knock.wav",
 PROJECT / "audio/door_creak.wav",
]
for path in AUDIO_FILES:
 assert path.is_file() and path.stat().st_size > 10_000, f"Missing generated audio: {path}"
 print(f"OK audio: {path.name} ({path.stat().st_size:,} bytes)")
