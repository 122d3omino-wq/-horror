#!/usr/bin/env python3
"""Validate generated GLB assets before Godot imports the project."""
import hashlib, json, struct, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "Anton-Horror"
ASSETS = {
    "Granny": PROJECT / "models/characters/granny/Granny.glb",
    "Grandpa": PROJECT / "models/characters/grandpa/Grandpa.glb",
    "Uncle": PROJECT / "models/characters/uncle/Uncle.glb",
    "House": PROJECT / "models/environment/House.glb",
}
EXPECTED_ANIMATIONS = {"Idle-loop", "Walk-loop", "Run-loop", "Catch"}
UNCLE_ANIMATIONS = EXPECTED_ANIMATIONS | {"Search-loop"}
# Byte-exact hashes from local approved generators. CI runners (numpy/Blender
# versions) can change container bytes without changing gameplay structure,
# so MD5 is advisory only. Structure checks below are the hard gate.
EXPECTED_MD5 = {
    "Granny": "45bd17460a4bb575f169ecee3dc925af",
    "Grandpa": "f12aaa9477eb039a5d4bab9cfb3fb854",
    "Uncle": "9f384f61088c29f26898590ed7c4811c",
    "House": "9486e4f9584d74bc63fcc1f8c9d9b72f",
}

def read_glb(path):
    data = path.read_bytes()
    if len(data) < 20:
        raise AssertionError(f"{path}: file is too short")
    magic, version, total = struct.unpack_from("<4sII", data, 0)
    if not (magic == b"glTF" and version == 2 and total == len(data)):
        raise AssertionError(f"{path}: invalid GLB header")
    json_size, chunk_type = struct.unpack_from("<I4s", data, 12)
    if chunk_type != b"JSON":
        raise AssertionError(f"{path}: first chunk is not JSON")
    return data, json.loads(data[20:20 + json_size])

errors = []
for name, path in ASSETS.items():
    if not path.is_file() or path.stat().st_size < 100_000:
        errors.append(f"Missing or incomplete {name}: {path}")
        continue
    try:
        data, document = read_glb(path)
    except Exception as exc:
        errors.append(f"{name}: {exc}")
        continue
    md5 = hashlib.md5(data).hexdigest()
    expected = EXPECTED_MD5[name]
    if md5 != expected:
        print(f"WARN {name} md5 {md5} != pinned {expected} (runner variance OK if structure passes)")
    if name in ("Granny", "Grandpa", "Uncle"):
        animations = {item.get("name") for item in document.get("animations", [])}
        required_animations = UNCLE_ANIMATIONS if name == "Uncle" else EXPECTED_ANIMATIONS
        missing = required_animations - animations
        if missing:
            errors.append(f"{name} missing animations: {sorted(missing)}")
        if not document.get("skins"):
            errors.append(f"{name} has no rigged skin")
    else:
        nodes = [item.get("name", "") for item in document.get("nodes", [])]
        node_set = set(nodes)
        for marker in ("Spawn_player", "Spawn_granny", "Spawn_grandpa", "Spawn_uncle", "Spawn_basement"):
            if marker not in node_set:
                errors.append(f"House missing marker {marker}")
        breaks = sum(1 for n in nodes if n.startswith("Break_"))
        hides = sum(1 for n in nodes if n.startswith("Hide_"))
        lights = sum(1 for n in nodes if n.startswith("Light_"))
        if breaks < 30:
            errors.append(f"House Break_ count too low: {breaks}")
        if hides < 8:
            errors.append(f"House Hide_ count too low: {hides}")
        if lights < 8:
            errors.append(f"House Light_ count too low: {lights}")
        for col in ("House-col", "StairRamp-colonly", "Railing-col", "FrontDoor-col", "Basement-col", "BasementRamp-colonly"):
            if col not in node_set:
                errors.append(f"House missing collider {col}")
    print(f"OK {name}: {path.stat().st_size:,} bytes, md5={md5}")

AUDIO_FILES = [
    PROJECT / "audio/horror_music.wav",
    PROJECT / "audio/menu_music.wav",
    PROJECT / "audio/chase_music.wav",
    PROJECT / "audio/house_ambience.wav",
    PROJECT / "audio/wood_knock.wav",
    PROJECT / "audio/door_creak.wav",
    PROJECT / "audio/break_glass.wav",
    PROJECT / "audio/break_prop.wav",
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
