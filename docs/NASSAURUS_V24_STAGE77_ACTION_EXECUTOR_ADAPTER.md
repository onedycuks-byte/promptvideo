# Nassaurus Studio v24 — Stage 77: Character Action Executor Adapter

## Scope
Introduces typed adapter bindings that translate queued character action intents
into renderer-neutral dispatch envelopes for a host runtime.

## Features
- Maps authored action types to adapter IDs, channels, and operation names.
- Preserves actor, goal, target actor, action ID, and detached metadata payload.
- Emits stable dispatch IDs from action ID and lifecycle update timestamp.
- Reports unbound action types and blocked actions as skipped.
- Supports movement, body/gesture, face, gaze, voice, and interaction channels
  through authored channel/operation strings without hard-coding a renderer.
- Validates duplicate action-type and adapter-ID bindings.
- Returns detached manifests without mutating the lifecycle ledger.

## Safety boundary
The adapter only compiles dispatch descriptions. It does not call adapter code,
start actions, update lifecycle status, manipulate GLB rigs, synthesize voice,
render frames, create MP4 files, or publish content. A separately authorized
host runtime must explicitly consume a dispatch envelope.
