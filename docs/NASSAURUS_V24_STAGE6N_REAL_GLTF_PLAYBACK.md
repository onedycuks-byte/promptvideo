# Nassaurus v24 Stage 6N — Real glTF Animation Playback Integration

## Goal
Stage 6N adds a browser integration test that exercises the adapter against a real glTF asset parsed by the installed Three.js `GLTFLoader`, rather than a mocked `AnimationMixer`.

## Files
- `nassaurus/renderer/fixtures/animated_root.gltf`: minimal glTF 2.0 fixture with one node and one LINEAR translation animation.
- `nassaurus/renderer/gltf_animation_integration.html`: loads the real Three.js module and `GLTFLoader`, parses the fixture, and passes its loaded animation to the Stage 6M adapter.
- `nassaurus/renderer/test_gltf_animation_integration.py`: serves the renderer directory locally and runs the browser test in Playwright Chromium.
- `nassaurus/renderer/animation_runtime_adapter.js`: exports the adapter to both CommonJS tests and the browser global.

## Acceptance assertion
The test commands animation index 0 at absolute time 0.5 seconds, then checks that the glTF node's actual Three.js position is x=0.5. A successful assertion proves that the fixture was parsed, a real `AnimationMixer` and `AnimationAction` were created, and the glTF animation track was evaluated.

## CI
The experimental renderer workflow runs this integration test after installing Three.js and Playwright Chromium, before rendering the separate silent smoke preview.

## Limits
This fixture proves basic GLTFLoader-to-AnimationMixer translation playback only. It is not a production character rig and does not validate skin deformation, bone hierarchy/retargeting, morph-target facial animation, lip-sync, gesture quality, camera composition, or full Nassaurus v24 engine behavior. Those require representative character assets and dedicated visual/browser acceptance tests.

## Production boundary
All files and workflow changes remain isolated to the experimental Nassaurus renderer. The production generator, scheduled publishing, TTS, FFmpeg production path, secrets, Facebook publisher, and auto-post behavior are unchanged.
