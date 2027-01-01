# Nassaurus v24 Stage 6M — Three.js Animation Runtime Adapter

## Purpose
Stage 6M is the first executable renderer-side consumer of the Stage 6L runtime-binding contract. It is isolated in `nassaurus/renderer/animation_runtime_adapter.js` and accepts an injected Three.js namespace, a loaded character root, and the actual `gltf.animations` array.

## Runtime behavior
- Creates one `THREE.AnimationMixer` for the supplied root.
- Resolves each Stage 6L `animation_index` against the loaded glTF animation array.
- Creates and caches `AnimationAction` instances through `mixer.clipAction`.
- Applies absolute `time_seconds`, enables and plays actions, and applies crossfade/layer weights with `setEffectiveWeight`.
- Stops actions omitted from the next frame and supports explicit disposal/uncaching.
- Calls `mixer.update(0)`: the Stage 6L contract supplies absolute timeline times, so the adapter does not advance clips a second time.
- Validates the entire incoming frame before mutating active actions and rejects missing indices, invalid times/weights, and duplicate animation indices.

## Tests
Node's built-in test runner uses a small injected mock of the Three.js API. It checks mixer/action lifecycle, time and weight application, action reuse, stale-action stopping, fail-closed validation, and disposal. No external npm package is required for these unit tests.

## Limits
These tests do not load a real GLB, instantiate WebGLRenderer, verify a character's skin/bind pose, prove track-to-bone or morph-target compatibility, or visually confirm playback in Chromium. The adapter delegates actual track evaluation to Three.js AnimationMixer; Stage 6L bone/morph metadata is not manually applied here. Real-asset browser validation remains a separate acceptance gate.

## Safety boundary
This adapter is not imported by the production generator and does not change the legacy renderer, scheduled jobs, TTS, FFmpeg packaging, upload/publishing, credentials, or Facebook auto-post. Production remains on the legacy path.
