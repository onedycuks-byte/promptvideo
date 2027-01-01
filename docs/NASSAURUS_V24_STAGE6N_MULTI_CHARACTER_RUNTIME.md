# Nassaurus Studio v24 — Stage 6N: Multi-Character Runtime Integration

## Purpose
Provide an opt-in browser runtime that loads more than one selected GLB actor
into the same Three.js scene. Each actor gets an independent scene root,
AnimationMixer, declared clip map, and lifecycle.

## API
Load `nassaurus/renderer/multi_character_runtime.js` and call:
- `createMultiCharacterRuntime(THREE, { scene, loader })`
- `await runtime.addActor(actorId, character, { resolveAssetUrl })`
- `runtime.play(actorId, clipIdOrName, { weight, fade_seconds })`
- `runtime.update(deltaSeconds)`
- `runtime.getActor(actorId)`
- `runtime.removeActor(actorId)`
- `runtime.dispose()`

The character object is expected to come from the accepted additive catalog.
Only `asset_status: ready` entries are loadable. Declared animation names
must match loaded GLB animation names exactly. Every actor has its own mixer;
loading or removing one actor does not replace the others.

## Safety / compatibility
- This is a standalone adapter and does not modify the existing production
  engine entry point, scene defaults, render workflow, or publish flow.
- It does not auto-select the added Rocketbox asset or replace Nassaurus.
- Asset URLs can be resolved by the caller, keeping deployment path policy
  outside this adapter.
- No automatic retargeting is attempted. Different skeletons must use their
  own GLB animation clips.
- No physics, IK, camera composition, audio, or MP4 rendering is performed.
- Callers must call `update(deltaSeconds)` once per frame from their own loop.

## Validation
Run `node --test tests/js/multi_character_runtime.test.js`.
The test uses a deterministic fake Three.js mixer and loader. It verifies
independent actors, clip validation, playback routing, update, removal and
disposal. It is a runtime-contract test, not a visual browser acceptance test.
