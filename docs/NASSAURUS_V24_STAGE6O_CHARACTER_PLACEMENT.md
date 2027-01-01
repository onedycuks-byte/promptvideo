# Nassaurus v24 — Stage 6O: Scene Placement & Character Coordination

## Purpose
Adds a renderer-neutral timed placement planner and an opt-in Three.js runtime bridge. Actors can be positioned, rotated, and authored to face another actor while preserving independent GLB roots and animation mixers.

## Python planning API
- `compile_character_placement_plan(plan)`: validates actor IDs, scene timing, keyframes, finite 3D vectors, and facing targets.
- `sample_character_placements(compiled, time_seconds)`: maps scene-local keyframes to global time, interpolating positions linearly and Euler rotations over the shortest angular path.
- `to_character_placement_manifest(compiled)`: exports deterministic JSON-compatible metadata.

Each track belongs to one actor and scene. Keyframe times are strictly increasing. A keyframe can define position, rotation, and/or `look_at_actor_id`. The planner does not assume a coordinate system, unit scale, or ground plane.

## Three.js runtime bridge
- `runtime.applyPlacements(placements)` applies a batch of position/rotation transforms and actor-to-actor facing.
- `runtime.getActorTransform(actorId)` returns the current local transform snapshot.
- Batch validation happens before mutation. Facing is applied after positions so targets use their updated positions.

## Boundaries
This stage does not calculate collision-free spacing, perform navigation/pathfinding, use IK, infer a character's forward axis, retarget animations, or render video. Three.js `lookAt` follows the host scene's coordinate convention; character models with nonstandard forward axes may need a model-specific correction. No production entry point or publishing flow is changed.
