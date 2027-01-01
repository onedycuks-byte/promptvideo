# Nassaurus Studio v24 — Stage 6J: Scene Director & Story Continuity

## Purpose
`scene_director.py` coordinates scene order, global time, camera/acting/interaction/prop/dialogue event references, and continuity metadata in one renderer-neutral story timeline.

## API
- `compile_story_timeline(plan)`: validates actors, props, scenes, sequential previous-scene links, transitions, continuity carry-over, event timing, and scene-local actor references.
- `sample_story_timeline(compiled, time_seconds)`: samples the active scene, location, continuity metadata, and active/elapsed events.
- `to_production_manifest(compiled)`: exports a stable `nassaurus.scene-timeline.v1` manifest.

Events use scene-local `at` and optional `duration`; compilation also assigns global `time`. Supported kinds: dialogue, emotion, interaction, prop, camera, transition. `ref_id` is an optional external cue ID, intentionally not resolved against other module internals.

## Continuity
Scenes are authored in sequence and may have gaps, but cannot overlap. Each scene after the first must name the immediately previous scene using `previous_scene_id`. `carry_actor_ids` must exist in the current scene; `carry_prop_ids` must exist in the story prop registry.

## Scope and limitations
Planning only. It does not render, load GLB assets, synthesize animation, generate camera movement, validate cross-module referenced IDs, run physics, generate audio, or publish content. It does not modify the existing v24 production pipeline or character registry.
