# Transport chunks for large GLB binaries

GitHub connector text APIs cannot push multi-megabyte binaries in one shot.
Assets are stored here as base64 parts and reassembled by `tools/decode_rescued_assets.py`.

Run before opening the Godot project or as a CI step:

```bash
python3 tools/decode_rescued_assets.py
```

Outputs:
- `characters/granny/Granny.glb`
- `characters/grandpa/Grandpa.glb`
- `environment/House.glb`
