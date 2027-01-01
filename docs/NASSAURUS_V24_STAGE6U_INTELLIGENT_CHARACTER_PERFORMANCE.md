# Nassaurus Studio v24 — Stage 6U: Intelligent Character Performance

## Scope
Adds a synchronization timeline for existing character-performance cues across channels such as body, face, voice, gaze, interaction and locomotion.

## Capabilities
- Group authored cues with a shared synchronization label.
- Calculate each cue's offset from its group's earliest cue.
- Add named timeline markers such as beats, impacts or dialogue anchors.
- Sample active cues, normalized progress, elapsed/remaining time and active sync groups.
- Export a detached adapter-facing manifest.

## API
- `compile_performance_timeline(actor_ids, cues, markers=())`
- `sample_performance_timeline(plan, time)`
- `to_performance_timeline_manifest(plan)`
- Records: `PerformanceCue`, `PerformanceMarker`

## Boundaries
This module synchronizes authored timing metadata; it does not generate dialogue, audio, facial expressions, gaze, body animation or gesture clips. It does not alter the production pipeline, GLB runtime, render process or publishing behavior.
