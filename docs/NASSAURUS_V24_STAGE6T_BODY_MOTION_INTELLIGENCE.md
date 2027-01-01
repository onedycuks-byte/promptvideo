# Nassaurus Studio v24 — Stage 6T: Body Motion Intelligence

## Scope
Adds a renderer-neutral authoring and sampling layer for timed body pose transitions and footstep cues.

## Capabilities
- Per-actor transitions across supported body-part channels: root, torso, head, arms, hands and legs.
- Scalar or 2D/3D numeric pose targets, linear or smoothstep easing, priority metadata.
- Left/right footstep cue timing, contact ratio and stride phase.
- Deterministic compile ordering, validation, time sampling and detached manifest export.

## API
- `compile_body_motion_plan(actor_ids, transitions, footsteps=())`
- `sample_body_motion_plan(plan, time)`
- `to_body_motion_manifest(plan)`
- Data records: `PoseTransition`, `FootstepCue`

## Boundaries
This stage does not load GLB skeletons, map bone names, retarget clips, calculate biomechanical balance, solve IK, simulate physics, or render animation/video. Pose values are authored hints for a future adapter; footstep contact is a cue window, not a physical collision result. Existing production pipelines remain unchanged.
