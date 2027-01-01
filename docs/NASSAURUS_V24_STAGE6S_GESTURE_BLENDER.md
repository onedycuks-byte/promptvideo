# Nassaurus Studio v27 — Intelligent Gesture Blending

## Purpose
Adds a renderer-neutral layer planner for body-part gesture blending. It is an
additive module and does not replace acting_director, motion_orchestrator, or the
multi-character runtime.

## API
- `compile_gesture_blend_plan(plan)`: validates actor layers and timing.
- `sample_gesture_blend_plan(compiled, time_seconds, actor_id=None)`: samples
  active layers, fade envelopes, and per-body-part override winners.
- `to_gesture_animation_manifest(compiled)`: exports adapter-facing descriptors.

## Layer fields
Required: unique `id`, `actor_id`, `clip_id`, `start`, `duration`.
Optional: `mask`, `weight` (0–1), `priority`, `blend_mode`,
`fade_in`, `fade_out`, `easing` (linear or smoothstep), and `params`.

Supported body masks: root, body, head, face, left_arm, right_arm, left_leg,
right_leg, legs, hands.

## Resolution
- Different body parts can animate concurrently.
- Additive layers remain effective alongside override layers.
- Override winners are resolved independently per actor and body part by priority,
  then latest start, then authored order.
- Fade-in and fade-out envelopes are sampled without modifying source clip data.
- Sampling uses a half-open interval: start <= time < end.

## Limitations
No GLB clip decoding, skeleton retargeting, actual pose blending, IK, constraints,
physics, collision handling, facial morph generation, renderer execution, or MP4.
The output needs a compatible animation adapter and matching rig/clip masks.
Existing characters and the production pipeline remain unchanged.
