# Nassaurus Studio v16 — Emotion & Reaction Director

## Purpose
Renderer-neutral emotional intent, timed intensity envelopes, and event-triggered reactions. Planning/compiler only.

## Features
- Ten emotion labels: neutral, happy, sad, angry, afraid, surprised, curious, concerned, disgusted, embarrassed.
- Intensity 0–1, fade-in/fade-out, linear or smoothstep easing.
- Stable priority ordering and actor filtering.
- Reaction rules triggered by dialogue, action, or interaction event names.
- Export to acting cues using face/head masks.

## Reaction semantics
A rule's actor_id is the reacting actor. Optional target_actor_id filters the event actor.
The caller supplies event.name, event.actor_id, and event time.

## Limits
No facial animation, lip sync, visemes, morph targets, or jaw motion is generated.
The current added GLB has no facial morph targets or jaw joint, so face/head cues
remain semantic intent until a compatible rig and renderer adapter are available.
Existing characters and the production/render pipeline are unchanged.

## API
- compile_emotion_plan(plan)
- sample_emotions(compiled, time_seconds, actor_id=None)
- compile_reaction_cues(compiled, event, time_seconds)
- to_acting_cues(compiled)

## Test
python -m unittest tests.test_nassaurus_emotion_director -v
