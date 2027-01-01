# Nassaurus v24 — Character State Machine

## Scope

This module is a deterministic planning/runtime layer. It selects named
animation clips and reports timing and blend weights. It does not evaluate
skeleton poses, sample GLTF channels, or call Three.js.

## State definition

Each `StateSpec` has a stable state name, clip ID, priority, loop flag,
interruptibility flag, and optional allow-list of next states.

## Transition rules

- A request for an unknown state or negative fade duration is rejected.
- A non-empty `allowed_next` list is enforced.
- A non-interruptible current state rejects ordinary requests.
- A lower-priority state cannot replace a higher-priority state.
- `force=True` is reserved for explicit director/emergency overrides.
- Crossfades expose outgoing and incoming clip weights in [0, 1].
- A completed crossfade removes the outgoing layer.

## Runtime boundary

The returned snapshot is intended for a future renderer adapter. A Three.js
adapter must map clip IDs to actual loaded AnimationAction objects and apply
weights/time values. Until that adapter exists, this module is not connected to
the Nassaurus v24 renderer or production pipeline.
