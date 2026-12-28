# ANTON HORROR — asset manifest

The following is the only authoritative list of runtime assets and their generators.

| Asset | Runtime path | Generator | Expected MD5 |
|---|---|---|---|
| Granny | Anton-Horror/models/characters/granny/Granny.glb | tools/characters/make_granny.py | 45bd17460a4bb575f169ecee3dc925af |
| Grandpa | Anton-Horror/models/characters/grandpa/Grandpa.glb | tools/characters/make_grandpa.py | f12aaa9477eb039a5d4bab9cfb3fb854 |
| House | Anton-Horror/models/environment/House.glb | tools/environment/make_house.py | 9486e4f9584d74bc63fcc1f8c9d9b72f |

## Generated audio
tools/audio/generate_ambience.py writes:
- Anton-Horror/audio/horror_music.wav
- Anton-Horror/audio/menu_music.wav
- Anton-Horror/audio/chase_music.wav
- Anton-Horror/audio/house_ambience.wav
- Anton-Horror/audio/wood_knock.wav
- Anton-Horror/audio/door_creak.wav
- Anton-Horror/audio/break_glass.wav
- Anton-Horror/audio/break_prop.wav

## Validation
Run from the repository root:

\`\`\`bash
python3 tools/validate_assets.py
\`\`\`

CI runs generators, validates outputs, imports Godot, runs gameplay tests, exports the Android APK and uploads the APK artifact. Generated GLBs and WAVs are build outputs; the scripts are the tracked source of truth.
