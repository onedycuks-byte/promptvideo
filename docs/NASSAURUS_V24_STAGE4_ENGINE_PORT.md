# Stage 4 — exact Nassaurus v24 engine port gate

## Source audit completed

The original user-supplied `nassaurus-studio-hybrid-v24.skill` archive is available for this integration. Its renderer source has been inspected locally:

- `scripts/engine.js`: 496 lines, 60,768 bytes.
- `scripts/render.py`: 70 lines, 5,315 bytes.
- `scripts/model_loader_bridge.js`: 12 lines, 577 bytes.
- `scripts/gltf-loader-entry.js`: 3 lines, 172 bytes.
- Reference fixture: `assets/contoh_rian_ke_masjid.json`.

The original engine is a real Three.js scene renderer, not the procedural smoke harness added in Stage 3. It exports `window.NASSAURUS_READY`, `window.TOTAL`, and `window.draw(frame)`; it builds scene-specific environments and characters, supports optional GLTF model loading with procedural fallback, and contains camera, action, facial, hand, prop, and timeline behavior.

## Why the original render.py must not be copied unchanged

The supplied `render.py` generates synthetic ambience and footsteps, mixes those into the MP4, and optionally mixes an external voice track. That conflicts with this repository's production rule: dialogue-only audio, no background ambience/music bed. The Stage 4 adapter must therefore reuse the original engine.js but own its own silent-frame/MP4 wrapper. Dialogue will remain the responsibility of PromptVideo's Edge TTS path and Stage 2 voice adapter.

## Port plan

1. Vendor the original `engine.js` byte-for-byte under `nassaurus/renderer/v24/engine.js`, recording its SHA-256.
2. Vendor the original model-loader bridge and optional GLTFLoader build entry separately. Keep GLTF loading opt-in; no remote model URLs in fixtures.
3. Add a dedicated preview renderer that loads the original engine, waits for `NASSAURUS_READY`, calls `draw(frame)`, and writes frames.
4. Keep the preview silent; encode H.264/AAC only when a separately supplied dialogue track exists. Never synthesize ambience or music.
5. Run the original Rian fixture plus single-character, multi-character, action/camera, prop, hand, and facial fixtures. Validate with ffprobe and inspect the resulting MP4s.
6. Keep the feature behind the existing experimental workflow. Do not route `generate.py` or the scheduled Facebook publisher to this renderer until three representative videos pass automated validation and human visual review.

## Current boundary

Stage 3 proved that Three.js 0.160.0, Chromium/SwiftShader, and FFmpeg can produce a valid 1080x1920 H.264 preview. It did **not** prove the full v24 engine. Stage 4 is not complete until the original 60,768-byte engine source and its runtime wrapper are committed and exercised by CI. Production remains `legacy`; no production workflow, secrets, publishing, script bank, or schedule are changed.
