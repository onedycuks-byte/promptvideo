# Stage 6Q — Live Facial Morph Animation

## Purpose

Prove that a glTF facial morph target is loaded by Three.js GLTFLoader and animated at runtime through the Stage 6M AnimationMixer adapter. This is a browser integration test, not merely a metadata validation.

## Fixture and assertions

`morph_animation_integration.html` creates a deterministic glTF 2.0 face mesh with one named morph target, `JawOpen`, and a LINEAR weights animation from 0 to 1 over one second. The Playwright test loads it in Chromium and asserts:

- GLTFLoader creates a mesh with one live `morphTargetInfluences` entry.
- The morph target dictionary resolves `JawOpen` to index 0.
- Applying the animation at absolute time 0.5 seconds changes the influence from 0 to 0.5.
- The runtime adapter can be disposed after playback.

Run from `nassaurus/renderer` after installing npm and Playwright dependencies:

```bash
python test_morph_animation_integration.py
```

The experimental renderer-preview workflow runs this integration test before producing its silent MP4 preview.

## Scope and limitations

This validates one synthetic morph target and a real Three.js animation track. It does not prove production facial quality, phoneme-to-viseme accuracy, audio-driven lip-sync, multi-target expression blending, or arbitrary character asset compatibility. The existing Python morph binding validator remains a metadata contract; this test independently proves the live runtime path for this fixture.

No production pipeline, TTS, audio, scheduler, publisher, or auto-post behavior is changed.
