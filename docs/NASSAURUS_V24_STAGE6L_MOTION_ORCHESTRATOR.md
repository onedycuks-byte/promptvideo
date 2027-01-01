# Nassaurus Studio v24 — Stage 6L: Motion & Animation Orchestrator

## Purpose
Unifies authored animation, acting, emotion, dialogue, lip-sync, interaction, prop and camera tracks into one global scene-aware timeline. Tracks are renderer-neutral descriptors with stable IDs, scene-local timing, global timing, priority, blend mode, channel masks and optional payload references.

## API
- `compile_motion_plan(plan)`: validates actor/scene registries, track kinds, clip references, timing, blend modes, masks and conflicting override tracks.
- `sample_motion_plan(compiled, time_seconds, actor_id=None)`: returns the active scene and active tracks at a global time.
- `to_animation_manifest(compiled)`: exports a stable `nassaurus.motion-plan.v1` manifest.

## Track kinds
`animation`, `acting`, `emotion`, `dialogue`, `lipsync`, `interaction`, `prop`, `camera`. Animation tracks require a `clip_id`; for example an existing GLB clip name such as `Walk`. Payloads can retain cue IDs from the specialized directors.

## Conflict policy
Two overlapping override tracks on the same actor and same mask channel in one scene are rejected. Additive tracks and disjoint masks may overlap. Equal-time tracks retain authoring order after priority ordering.

## Scope and limitations
This module orchestrates metadata; it does not load or play GLB clips, generate keyframes, solve IK, synthesize facial motion, mix audio, control cameras or render MP4. Existing GLB clips remain optional references, and no character or legacy production pipeline is replaced.
