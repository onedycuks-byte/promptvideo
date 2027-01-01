# Nassaurus v24 Stage 5D — Camera Plan Adapter

## Delivered
- Added `nassaurus/qa/camera_plan_adapter.py`.
- Converts a validated portrait camera plan into renderer-neutral per-shot directives.
- Carries shot id/size, world camera target, normalized subject bounds, anchor offset, character-height target/tolerance, transition, safe zone and overlay regions.
- Rejects invalid plans before producing directives.

## Important integration boundary
This is an adapter/data-contract step, not yet a camera correction in the original Three.js render. The v24 engine bundle is stored as a ZIP archive in the repository and the current render wrapper does not expose a documented camera-control API. The adapter therefore reports `renderer_binding: pending_v24_camera_api` and does not pretend to control the camera.

## Next required work
1. Inspect the archived v24 `engine.js` camera creation and per-frame update path.
2. Add a narrow bridge at the actual camera update point, rather than guessing global variable names.
3. Map normalized frame offsets and character-height target to the engine's real camera projection and world-space subject bounds.
4. Re-render the same fixture and compare contact sheets before/after.
5. Keep legacy production and Facebook publishing untouched until visual review passes.

## Validation
Unit tests cover shot conversion, anchor offsets, height-ratio midpoint, invalid plans and input immutability.
