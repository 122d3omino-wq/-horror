#!/usr/bin/env python3
"""Validate generated GLB assets before Godot imports the project."""
import hashlib, json, struct, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "Anton-Horror"
ASSETS = {
    "Granny": PROJECT / "models/characters/granny/Granny.glb",
    "Grandpa": PROJECT / "models/characters/grandpa/Grandpa.glb",
    "House": PROJECT / "models/environment/House.glb",
}
EXPECTED_ANIMATIONS = {"Idle-loop", "Walk-loop", "Run-loop", "Catch"}
# Byte-exact hashes from the approved generators. Granny is exported via Blender
# in CI; minor Blender version differences can change the container bytes while
# keeping the same rig/animations, so Granny MD5 is soft.
EXPECTED_MD5 = {
    "Granny": "45bd17460a4bb575f169ecee3dc925af",
    "Grandpa": "f12aaa9477eb039a5d4bab9cfb3fb854",
    "House": "9486e4f9584d74bc63fcc1f8c9d9b72f",
}
SOFT_MD5 = {"Granny"}

def read_glb(path):
    data = path.read_bytes()
    assert len(data) >= 20, f"{path}: file is too short"
    magic, version, total = struct.unpack_from("<4sII", data, 0)
    assert magic == b"glTF" and version == 2 and total == len(data), f"{path}: invalid GLB header"
    json_size, chunk_type = struct.unpack_from("<I4s", data, 12)
    assert chunk_type == b"JSON", f"{path}: first chunk is not JSON"
    return data, json.loads(data[20:20 + json_size])

errors = []
for name, path in ASSETS.items():
    if not path.is_file() or path.stat().st_size < 100_000:
        errors.append(f"Missing or incomplete {name}: {path}")
        continue
    data, document = read_glb(path)
    md5 = hashlib.md5(data).hexdigest()
    expected = EXPECTED_MD5[name]
    if md5 != expected:
        msg = f"{name} md5 {md5} != expected {expected}"
        if name in SOFT_MD5:
            print(f"WARN {msg} (Blender export variance accepted if structure is OK)")
        else:
            errors.append(msg)
    if name in ("Granny", "Grandpa"):
        animations = {item.get("name") for item in document.get("animations", [])}
        missing = EXPECTED_ANIMATIONS - animations
        if missing:
            errors.append(f"{name} missing animations: {sorted(missing)}")
        if not document.get("skins"):
            errors.append(f"{name} has no rigged skin")
    else:
        nodes = [item.get("name", "") for item in document.get("nodes", [])]
        node_set = set(nodes)
        for marker in ("Spawn_player", "Spawn_granny", "Spawn_grandpa"):
            if marker not in node_set:
                errors.append(f"House missing marker {marker}")
        breaks = sum(1 for n in nodes if n.startswith("Break_"))
        hides = sum(1 for n in nodes if n.startswith("Hide_"))
        lights = sum(1 for n in nodes if n.startswith("Light_"))
        if breaks != 39:
            errors.append(f"House Break_ count {breaks} != 39")
        if hides != 11:
            errors.append(f"House Hide_ count {hides} != 11")
        if lights != 11:
            errors.append(f"House Light_ count {lights} != 11")
        for col in ("House-col", "StairRamp-colonly", "Railing-col", "FrontDoor-col", "Ground-col"):
            if col not in node_set:
                errors.append(f"House missing collider {col}")
    print(f"OK {name}: {path.stat().st_size:,} bytes, md5={md5}")

AUDIO_FILES = [
    PROJECT / "audio/horror_music.wav",
    PROJECT / "audio/house_ambience.wav",
    PROJECT / "audio/wood_knock.wav",
    PROJECT / "audio/door_creak.wav",
]
for path in AUDIO_FILES:
    if not path.is_file() or path.stat().st_size < 10_000:
        errors.append(f"Missing generated audio: {path}")
    else:
        print(f"OK audio: {path.name} ({path.stat().st_size:,} bytes)")

if errors:
    print("VALIDATION FAILED:")
    for e in errors:
        print(" -", e)
    sys.exit(1)
print("All assets validated.")
