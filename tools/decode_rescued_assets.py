#!/usr/bin/env python3
"""Reassemble base64-chunked GLB assets into real binary models."""
from __future__ import annotations

import base64
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHUNK_ROOT = ROOT / "Anton-Horror" / "models" / "_transport"

TARGETS = {
    "granny": ROOT / "Anton-Horror" / "models" / "characters" / "granny" / "Granny.glb",
    "grandpa": ROOT / "Anton-Horror" / "models" / "characters" / "grandpa" / "Grandpa.glb",
    "house": ROOT / "Anton-Horror" / "models" / "environment" / "House.glb",
}


def decode_one(name: str) -> None:
    meta_path = CHUNK_ROOT / name / "meta.txt"
    if not meta_path.exists():
        print(f"skip {name}: no transport meta")
        return
    meta = dict(
        line.strip().split("=", 1) for line in meta_path.read_text().splitlines() if "=" in line
    )
    parts = int(meta["parts"])
    expected_md5 = meta.get("md5", "")
    payload = []
    for i in range(parts):
        part = CHUNK_ROOT / name / f"part{i:02d}.b64"
        if not part.exists():
            raise SystemExit(f"missing chunk {part}")
        payload.append(part.read_text().strip())
    raw = base64.b64decode("".join(payload))
    digest = hashlib.md5(raw).hexdigest()
    if expected_md5 and digest != expected_md5:
        raise SystemExit(f"{name} md5 mismatch: {digest} != {expected_md5}")
    out = TARGETS[name]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(raw)
    print(f"wrote {out} ({len(raw)} bytes, md5={digest})")


def main() -> int:
    for name in TARGETS:
        decode_one(name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
