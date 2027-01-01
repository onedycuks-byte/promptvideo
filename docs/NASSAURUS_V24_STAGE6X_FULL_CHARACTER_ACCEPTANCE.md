# Stage 6X — Unified Character Acceptance Orchestrator

## Purpose
Combines existing rig-manifest, glTF structure, bone mapping, morph binding,
asset/clip registry, and glTF animation metadata checks into one fail-closed
report for one character asset.

## API
`evaluate_character_acceptance(manifest, gltf_document, registry_data, ...)`

Optional explicit bone and morph mappings are supported. The report includes
one pass/fail result per gate. Invalid manifest or glTF structure stops later
gates; any failed required gate prevents acceptance.

## Test evidence
Six tests use a deliberately synthetic glTF metadata fixture to exercise the
orchestrator's pass and failure paths. The fixture is not a production character.

## Boundaries
`METADATA_ACCEPTED` means only that the metadata gates passed. It does not
decode buffer/accessor payloads, run a browser renderer, prove deformation,
judge visual quality, or synchronize to real audio. A production asset still
requires browser runtime tests and human visual/audio acceptance.

At the time of this stage, repository audit found no production Bimo/Jaka
GLB/GLTF asset. Therefore these tests cannot be represented as acceptance of
either production character.
