# Nassaurus v24 — Stage 6V: Character Performance Pipeline

## Purpose
A deterministic, renderer-neutral aggregation layer for authored character tracks from motion, acting, gesture, body-motion, and synchronization planning modules.

## Contract
- Each track declares a unique ID, actor, channel, source module, start, duration, optional priority/blend mode, and dictionary payload.
- Actors must be declared. Track and marker IDs share one uniqueness namespace.
- Track intervals are start-inclusive and end-exclusive.
- Overlapping channels are preserved; this layer does not resolve renderer-specific blending.
- Sampling reports normalized progress, elapsed and remaining time.
- Manifest export is deeply detached from the compiled plan.

## Integration boundary
Existing subsystem outputs can be adapted into the canonical track descriptor without changing their APIs. The module does not import or mutate subsystem plans, decode GLB skeletons, retarget clips, synthesize speech, run IK/physics, invoke Three.js, render MP4, or change production entrypoints.

## Validation
Run:
`python -m unittest tests.test_nassaurus_character_performance_pipeline -v`
