# Nassaurus v24 — Character Rig & Asset Contract

## Purpose

The rig manifest is a renderer-neutral contract for describing a character
asset before loading it. It gives the character pipeline one predictable
vocabulary for asset location, coordinate axes, unit scale, bone hierarchy,
required bones, morph targets, animation clips, and clip track references.

It does **not** parse GLB/GLTF binary contents, prove that a model loads, or
prove that a named bone or morph target exists inside the actual file. Those
checks require the asset-inspection adapter, which is a later stage.

## Manifest shape

- `schema_version`: currently `1`.
- `character_id`: stable character identifier.
- `asset.format`: `glb`, `gltf`, or `procedural`.
- `asset.uri`: repository-relative asset path for GLB/GLTF; omitted for
  procedural characters.
- `coordinate_system`: distinct `up_axis` and `forward_axis`.
- `unit_scale_meters`: positive conversion scale.
- `rig.bones`: unique bone IDs with optional parent IDs.
- `rig.required_bones`: IDs that must be present in the declared skeleton.
- `rig.morph_targets`: unique morph target names.
- `animation_clips`: unique clip IDs, positive durations, optional source FPS,
  and tracks targeting a declared bone, morph target, or root.

## Validation guarantees

The validator rejects unsafe relative paths, duplicate IDs, missing parents,
self-parenting, hierarchy cycles, missing required bones, duplicate morph
targets, invalid clip durations/FPS, and animation tracks pointing to
undeclared targets.

The validator checks manifest consistency only. A future GLB/GLTF inspector
must compare these declarations against the actual file contents.

## Integration policy

This module is isolated under `nassaurus/core`. It does not alter
`generate.py`, legacy rendering, scheduling, TTS, Facebook publishing, or
production secrets. It is not yet wired into the render path.
