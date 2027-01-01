# Nassaurus Studio v24 — Stage 78: Character Runtime Dispatch Bridge

## Purpose
Adds a runtime-contract validation boundary between action adapter envelopes and
a named host runtime. The bridge packages only commands whose actor, optional
target actor, and channel are explicitly registered by the caller.

## Capabilities
- Requires an explicit runtime ID, actor registry, and supported-channel list.
- Validates adapter dispatch envelope schema and required identifiers.
- Rejects unknown actors, unknown target actors, unsupported channels, and
  lifecycle states other than queued.
- Generates deterministic runtime-scoped command IDs.
- Deep-copies payloads into detached command batches.
- Reports accepted and rejected command counts with machine-readable reasons.

## Safety and integration boundary
This module does not locate or launch a renderer, invoke adapter methods, change
action coordinator state, move characters, manipulate skeletons, synthesize
audio, render frames, create MP4 files, or publish content. The returned batch
is a contract for an explicitly integrated host runtime; execution remains
outside this repository module and requires a separate runtime implementation.
