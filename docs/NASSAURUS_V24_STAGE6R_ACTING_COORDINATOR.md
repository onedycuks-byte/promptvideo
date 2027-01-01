# Nassaurus Studio v26 — Intelligent Acting & Motion Coordination

## Purpose
The performance coordinator combines normalized cues from existing directors into
one deterministic actor-performance timeline. It is additive: it does not replace
acting, emotion, dialogue, interaction, movement, or camera modules.

## API
- `compile_performance_plan(plan)`: validates actors and cue definitions.
- `sample_performance_plan(compiled, time_seconds, actor_id=None)`: samples active
  cues and resolves exclusive override cues per actor/channel.
- `to_performance_manifest(compiled)`: exports adapter-facing track descriptors.

## Cue types and default channels
| Type | Default channel |
| --- | --- |
| movement | locomotion |
| acting | body |
| emotion | face |
| dialogue | voice |
| interaction | interaction |
| gaze | gaze |

Each cue has a unique id, actor_id, type, start, and positive duration. Optional
fields include priority, blend_mode, channel, target, target_actor_id, and payload.

## Coordination rules
- Different channels may overlap.
- Additive cues remain effective alongside override cues.
- For simultaneous override cues on the same actor/channel, highest priority wins.
- Equal-priority override ties select the cue with the latest start; remaining ties
  preserve authored order.
- A cue can target another actor only when that actor is declared in the plan.
- Sampling uses a half-open interval: start <= time < end.

## Scope and limitations
This module coordinates authored semantic cues; it does not generate body motion,
facial animation, phonemes, audio, gaze transforms, IK, retargeting, physics, or MP4.
Visible facial results still require compatible face/jaw rig controls and a renderer
adapter. Existing GLB character assets and the v24 production pipeline are unchanged.
