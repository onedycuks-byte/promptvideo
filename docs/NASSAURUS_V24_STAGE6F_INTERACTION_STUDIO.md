# Nassaurus Studio v14 — Character Interaction Studio

## Goal
A renderer-neutral interaction-planning layer for character-to-character and character-to-prop staging. It makes interaction intent explicit before any renderer or animation runtime is involved.

## Supported interaction types
- Actor targets: `handshake`, `talk_to`, `react_to`, `approach`, `look_at`, `point_to`, `touch`, `give`, `receive`.
- Prop targets: `approach`, `look_at`, `point_to`, `touch`, `give`, `receive`.

Each interaction carries an actor, target type/id, start/duration, optional contact mode, optional distance, priority, cue, and extensible params.

## API
- `compile_interaction_plan(plan)`: validates identifiers, participants, types, timing, and metadata; returns stable time/priority/id ordering.
- `active_interactions(compiled, time_seconds, actor_id=None)`: samples the half-open interval [start, end); an actor-target interaction is visible to both participants.
- `to_acting_cues(compiled)`: exports renderer-neutral descriptors shaped for the acting director. It does not generate motion or silently change existing action plans.

## Example
```json
{
  "actors": ["bimo", "jaka"],
  "props": ["box"],
  "interactions": [
    {"id":"greet","actor_id":"bimo","target_type":"actor","target_id":"jaka",
     "type":"handshake","start":1,"duration":2,"contact":"grip"}
  ]
}
```

## Limits and safety
This stage plans intent and timing only. It does not solve inverse kinematics, guarantee hand contact, move props, retarget rigs, or drive a renderer. Existing production generation, TTS, FFmpeg, scheduling, and publishing paths are unchanged. No MP4 render or auto-post is triggered.
