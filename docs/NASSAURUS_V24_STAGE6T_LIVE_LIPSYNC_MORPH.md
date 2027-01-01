# Nassaurus v24 — Stage 6T: Live Viseme-to-Morph Browser Integration

## Purpose
Prove that the Stage 6S absolute-time lip-sync adapter can drive morph targets on a real mesh loaded by Three.js GLTFLoader in Chromium.

## Fixture and assertions
The test loads a synthetic glTF 2.0 face mesh with named `JawOpen` and `LipClose` morph targets. The Stage 6S adapter receives deterministic absolute-time events:
- `A` from 0–1 seconds: sets `JawOpen` to 0.8.
- `MBP` from 1–2 seconds: closes the jaw and sets `LipClose` to 1 using an absolute descriptor.
- After 2 seconds: resets controlled morph targets to neutral.

The Playwright test checks the actual `morphTargetInfluences` values after loading the fixture through Three.js GLTFLoader.

## What this proves
- The browser can load a glTF face mesh with named morph targets.
- The Stage 6S lip-sync adapter resolves names and applies absolute-time viseme values to live Three.js morph influences.
- MBP closure and neutral gaps reset deterministically.

## Limitations
- Synthetic fixture only; not a production character asset.
- Events are supplied fixture data, not generated from actual Edge TTS audio analysis.
- Does not prove acoustic phoneme recognition, forced alignment, audio/video perceptual synchronization, multi-character scene quality, or production readiness.
- Does not modify the legacy production TTS, FFmpeg, publishing, scheduling, or Facebook workflows.

## Validation
Run from `nassaurus/renderer`:
```bash
python test_lipsync_morph_integration.py
```
