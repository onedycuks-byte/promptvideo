# Nassaurus v24 integration — Stage 3 renderer preview

This stage adds an isolated Three.js/Chromium smoke-render harness and a separate workflow. It is a first runtime check of the Three.js rendering environment, **not yet the complete 73-file Nassaurus v24 engine port**. The original v24 renderer and full procedural feature set remain under review before being copied into this repository.

## Preview scope

- Three.js pinned to 0.160.0.
- Chromium with SwiftShader renders a procedural Rian character in three camera shots (rear follow, front follow, reveal).
- 1080x1920, 30 FPS, H.264 MP4.
- ffprobe verifies resolution, codec, duration, and absence of an audio stream.
- MP4 is uploaded as a GitHub Actions artifact for visual review.

## Safety

The preview is explicitly silent. It does not synthesize ambience, dialogue, or music. It does not call Edge TTS or Facebook. It does not change generate.py, the production workflow, publishing logic, secrets, or schedule. It runs only manually or when renderer preview files change in a pull request.

## Known limits

This smoke harness does not yet port the complete v24 engine.js, arbitrary GLB/GLTF loading, all character/action/pose/prop/contact studios, or Stage 2's voice adapter. A successful MP4 will prove only that this isolated Three.js browser renderer works for the supplied three-shot fixture. Production remains legacy.
