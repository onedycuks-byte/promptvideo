# Nassaurus v24 Stage 6I — Skeleton & Bone Mapping

## Implemented

- Resolve canonical manifest bone IDs to glTF node indices by exact node name.
- Support explicit per-bone node-index or node-name overrides.
- Reject ambiguous names and duplicate node assignments.
- Check mapped parent-child hierarchy against the manifest.
- Check required mapped bones are present in glTF skin joint lists.
- Return a deterministic mapping report.

## API

build_bone_mapping(manifest, gltf_document, explicit_mapping=None,
require_all_bones=True, require_parent_match=True).

## Limitations

This is metadata mapping, not skeleton retargeting. It does not compare bind
poses, inverse-bind matrix values, bone orientations, scale conventions,
deformation quality, or animation track semantics. It does not load a Three.js
Skeleton or AnimationMixer. Real asset validation still requires actual GLB
files and renderer integration.
